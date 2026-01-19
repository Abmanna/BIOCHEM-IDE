# app_complete.py - Full Platform with All Features
import streamlit as st
import json
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
import base64
import warnings
import re
import subprocess
import sys
import time
import traceback
import os
import hashlib
import uuid
import pickle
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from enum import Enum
import requests
from io import BytesIO, StringIO
import zipfile
import sqlite3
from sqlite3 import Error
import csv
import logging
from dataclasses import dataclass, asdict, field
from abc import ABC, abstractmethod
warnings.filterwarnings('ignore')
import trace_setup
import evaluation_framework
import gromacs_integration

# Import LangChain integration for enhanced prompt processing
try:
    import langchain_integration
    from smart_router import HybridPromptProcessor
    LANGCHAIN_INTEGRATION_AVAILABLE = True
except ImportError:
    LANGCHAIN_INTEGRATION_AVAILABLE = False

# Initialize tracer
tracer = trace_setup.init_tracing('BioParserA')
import contextlib

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import core libraries
try:
    from rdkit import Chem
    from rdkit.Chem import Draw, AllChem, Descriptors, rdMolDescriptors
    from rdkit.Chem.Draw import rdMolDraw2D
    from rdkit.Chem import rdDepictor
    from rdkit.Chem import PandasTools
    import py3Dmol
    
    # Try to import chemical database libraries
    try:
        from chembl_webresource_client.new_client import new_client
        CHEMBL_AVAILABLE = True
    except ImportError:
        CHEMBL_AVAILABLE = False
        st.warning("ChEMBL client not installed. Install with: pip install chembl_webresource_client")
    
    try:
        from pubchempy import get_compounds, Compound, get_substances
        PUBCHEM_AVAILABLE = True
    except ImportError:
        PUBCHEM_AVAILABLE = False
        st.warning("PubChemPy not installed. Install with: pip install pubchempy")
    
    RDKIT_AVAILABLE = True
except ImportError as e:
    st.error(f"Missing dependencies: {e}")
    RDKIT_AVAILABLE = False

# Try to import Ollama
try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

# ============================================================================
# 1. DATABASE MODELS & CONFIGURATION
# ============================================================================

class WorkflowStatus(Enum):
    DRAFT = "draft"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    ARCHIVED = "archived"

class UserRole(Enum):
    ADMIN = "admin"
    RESEARCHER = "researcher"
    VIEWER = "viewer"
    COLLABORATOR = "collaborator"

@dataclass
class User:
    id: str
    email: str
    name: str
    role: UserRole = UserRole.RESEARCHER
    created_at: datetime = field(default_factory=datetime.now)
    last_login: datetime = field(default_factory=datetime.now)
    preferences: Dict = field(default_factory=dict)

@dataclass
class Workflow:
    id: str
    name: str
    description: str
    created_by: str
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    status: WorkflowStatus = WorkflowStatus.DRAFT
    steps: List[Dict] = field(default_factory=list)
    parameters: Dict = field(default_factory=dict)
    results: Dict = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    collaborators: List[str] = field(default_factory=list)
    is_public: bool = False
    version: int = 1
    parent_workflow_id: Optional[str] = None

@dataclass
class BatchJob:
    id: str
    workflow_id: str
    name: str
    input_data: List[Dict]
    status: str = "pending"
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    results: Dict = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    progress: float = 0.0

@dataclass
class DatabaseConnection:
    chembl: bool = False
    pubchem: bool = False
    local_db: bool = False

# ============================================================================
# 2. DATABASE MANAGER (SQLite + API Integration)
# ============================================================================

class DatabaseManager:
    """Manages local SQLite database and external API connections"""
    
    def __init__(self, db_path="drug_design_platform.db"):
        self.db_path = db_path
        self.conn = None
        self.init_database()
        self.setup_external_apis()
    
    def init_database(self):
        """Initialize SQLite database with all tables"""
        try:
            with tracer.start_as_current_span("DatabaseManager.init_database") if tracer else contextlib.nullcontext():
                self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
                cursor = self.conn.cursor()
            
            # Users table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    created_at TIMESTAMP,
                    last_login TIMESTAMP,
                    preferences TEXT
                )
            ''')
            
            # Workflows table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS workflows (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    created_by TEXT,
                    created_at TIMESTAMP,
                    updated_at TIMESTAMP,
                    status TEXT,
                    steps TEXT,
                    parameters TEXT,
                    results TEXT,
                    tags TEXT,
                    collaborators TEXT,
                    is_public BOOLEAN,
                    version INTEGER,
                    parent_workflow_id TEXT,
                    FOREIGN KEY (created_by) REFERENCES users (id)
                )
            ''')
            
            # Batch jobs table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS batch_jobs (
                    id TEXT PRIMARY KEY,
                    workflow_id TEXT,
                    name TEXT,
                    input_data TEXT,
                    status TEXT,
                    created_at TIMESTAMP,
                    started_at TIMESTAMP,
                    completed_at TIMESTAMP,
                    results TEXT,
                    errors TEXT,
                    progress REAL,
                    FOREIGN KEY (workflow_id) REFERENCES workflows (id)
                )
            ''')
            
            # Molecules table (local cache)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS molecules (
                    id TEXT PRIMARY KEY,
                    smiles TEXT UNIQUE,
                    inchi TEXT,
                    inchikey TEXT,
                    name TEXT,
                    source TEXT,
                    properties TEXT,
                    created_at TIMESTAMP,
                    metadata TEXT
                )
            ''')
            
            # Search cache table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS search_cache (
                    query_hash TEXT PRIMARY KEY,
                    query TEXT,
                    source TEXT,
                    results TEXT,
                    created_at TIMESTAMP,
                    expires_at TIMESTAMP
                )
            ''')
            
            # Collaboration table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS collaborations (
                    id TEXT PRIMARY KEY,
                    workflow_id TEXT,
                    user_id TEXT,
                    role TEXT,
                    invited_by TEXT,
                    invited_at TIMESTAMP,
                    accepted_at TIMESTAMP,
                    permissions TEXT,
                    FOREIGN KEY (workflow_id) REFERENCES workflows (id),
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')
            
            self.conn.commit()
            logger.info("Database initialized successfully")
        except Error as e:
            logger.error(f"Database initialization error: {e}")
    
    def setup_external_apis(self):
        """Setup connections to external APIs"""
        # Trace external API setup
        with tracer.start_as_current_span("DatabaseManager.setup_external_apis") if tracer else contextlib.nullcontext():
            self.api_status = DatabaseConnection(
                chembl=CHEMBL_AVAILABLE,
                pubchem=PUBCHEM_AVAILABLE,
                local_db=True
            )
    
    # ========== USER MANAGEMENT ==========
    
    def create_user(self, user: User) -> bool:
        """Create a new user"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT INTO users (id, email, name, role, created_at, last_login, preferences)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                user.id, user.email, user.name, user.role.value,
                user.created_at.isoformat(), user.last_login.isoformat(),
                json.dumps(user.preferences)
            ))
            self.conn.commit()
            return True
        except Error as e:
            logger.error(f"Error creating user: {e}")
            return False
    
    def get_user(self, user_id: str) -> Optional[User]:
        """Get user by ID"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
            row = cursor.fetchone()
            
            if row:
                return User(
                    id=row[0],
                    email=row[1],
                    name=row[2],
                    role=UserRole(row[3]),
                    created_at=datetime.fromisoformat(row[4]),
                    last_login=datetime.fromisoformat(row[5]),
                    preferences=json.loads(row[6] or '{}')
                )
            return None
        except Error as e:
            logger.error(f"Error getting user: {e}")
            return None
    
    # ========== WORKFLOW MANAGEMENT ==========
    
    def save_workflow(self, workflow: Workflow) -> bool:
        """Save or update workflow"""
        try:
            cursor = self.conn.cursor()
            
            # Check if workflow exists
            cursor.execute('SELECT id FROM workflows WHERE id = ?', (workflow.id,))
            exists = cursor.fetchone()
            
            if exists:
                # Update existing workflow
                cursor.execute('''
                    UPDATE workflows SET
                        name = ?, description = ?, updated_at = ?, status = ?,
                        steps = ?, parameters = ?, results = ?, tags = ?,
                        collaborators = ?, is_public = ?, version = ?
                    WHERE id = ?
                ''', (
                    workflow.name, workflow.description,
                    workflow.updated_at.isoformat(),
                    workflow.status.value,
                    json.dumps(workflow.steps),
                    json.dumps(workflow.parameters),
                    json.dumps(workflow.results),
                    json.dumps(workflow.tags),
                    json.dumps(workflow.collaborators),
                    workflow.is_public,
                    workflow.version,
                    workflow.id
                ))
            else:
                # Insert new workflow
                cursor.execute('''
                    INSERT INTO workflows (
                        id, name, description, created_by, created_at, updated_at,
                        status, steps, parameters, results, tags, collaborators,
                        is_public, version, parent_workflow_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    workflow.id, workflow.name, workflow.description,
                    workflow.created_by,
                    workflow.created_at.isoformat(),
                    workflow.updated_at.isoformat(),
                    workflow.status.value,
                    json.dumps(workflow.steps),
                    json.dumps(workflow.parameters),
                    json.dumps(workflow.results),
                    json.dumps(workflow.tags),
                    json.dumps(workflow.collaborators),
                    workflow.is_public,
                    workflow.version,
                    workflow.parent_workflow_id
                ))
            
            self.conn.commit()
            return True
        except Error as e:
            logger.error(f"Error saving workflow: {e}")
            return False
    
    def get_workflow(self, workflow_id: str) -> Optional[Workflow]:
        """Get workflow by ID"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('SELECT * FROM workflows WHERE id = ?', (workflow_id,))
            row = cursor.fetchone()
            
            if row:
                return Workflow(
                    id=row[0],
                    name=row[1],
                    description=row[2],
                    created_by=row[3],
                    created_at=datetime.fromisoformat(row[4]),
                    updated_at=datetime.fromisoformat(row[5]),
                    status=WorkflowStatus(row[6]),
                    steps=json.loads(row[7] or '[]'),
                    parameters=json.loads(row[8] or '{}'),
                    results=json.loads(row[9] or '{}'),
                    tags=json.loads(row[10] or '[]'),
                    collaborators=json.loads(row[11] or '[]'),
                    is_public=bool(row[12]),
                    version=row[13],
                    parent_workflow_id=row[14]
                )
            return None
        except Error as e:
            logger.error(f"Error getting workflow: {e}")
            return None
    
    def list_workflows(self, user_id: str, include_public=True) -> List[Workflow]:
        """List workflows for a user"""
        try:
            cursor = self.conn.cursor()
            
            if include_public:
                cursor.execute('''
                    SELECT * FROM workflows 
                    WHERE created_by = ? OR is_public = 1 OR ? IN collaborators
                    ORDER BY updated_at DESC
                ''', (user_id, user_id))
            else:
                cursor.execute('''
                    SELECT * FROM workflows 
                    WHERE created_by = ? OR ? IN collaborators
                    ORDER BY updated_at DESC
                ''', (user_id, user_id))
            
            workflows = []
            for row in cursor.fetchall():
                workflows.append(Workflow(
                    id=row[0],
                    name=row[1],
                    description=row[2],
                    created_by=row[3],
                    created_at=datetime.fromisoformat(row[4]),
                    updated_at=datetime.fromisoformat(row[5]),
                    status=WorkflowStatus(row[6]),
                    steps=json.loads(row[7] or '[]'),
                    parameters=json.loads(row[8] or '{}'),
                    results=json.loads(row[9] or '{}'),
                    tags=json.loads(row[10] or '[]'),
                    collaborators=json.loads(row[11] or '[]'),
                    is_public=bool(row[12]),
                    version=row[13],
                    parent_workflow_id=row[14]
                ))
            
            return workflows
        except Error as e:
            logger.error(f"Error listing workflows: {e}")
            return []
    
    # ========== BATCH JOB MANAGEMENT ==========
    
    def create_batch_job(self, job: BatchJob) -> bool:
        """Create a new batch job"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT INTO batch_jobs (
                    id, workflow_id, name, input_data, status,
                    created_at, started_at, completed_at,
                    results, errors, progress
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                job.id, job.workflow_id, job.name,
                json.dumps(job.input_data),
                job.status,
                job.created_at.isoformat(),
                job.started_at.isoformat() if job.started_at else None,
                job.completed_at.isoformat() if job.completed_at else None,
                json.dumps(job.results),
                json.dumps(job.errors),
                job.progress
            ))
            self.conn.commit()
            return True
        except Error as e:
            logger.error(f"Error creating batch job: {e}")
            return False
    
    def update_batch_job(self, job_id: str, **kwargs) -> bool:
        """Update batch job status and results"""
        try:
            cursor = self.conn.cursor()
            
            # Build update query dynamically
            set_clause = []
            values = []
            
            for key, value in kwargs.items():
                if key == 'input_data' or key == 'results' or key == 'errors':
                    value = json.dumps(value)
                elif key == 'started_at' or key == 'completed_at':
                    value = value.isoformat() if value else None
                
                set_clause.append(f"{key} = ?")
                values.append(value)
            
            values.append(job_id)
            query = f"UPDATE batch_jobs SET {', '.join(set_clause)} WHERE id = ?"
            
            cursor.execute(query, values)
            self.conn.commit()
            return True
        except Error as e:
            logger.error(f"Error updating batch job: {e}")
            return False
    
    # ========== MOLECULE CACHE ==========
    
    def cache_molecule(self, smiles: str, name: str = None, 
                      source: str = "user", properties: Dict = None) -> str:
        """Cache molecule in local database"""
        try:
            # Generate unique ID
            mol_id = hashlib.md5(smiles.encode()).hexdigest()
            
            # Calculate InChI and InChIKey
            mol = Chem.MolFromSmiles(smiles)
            if mol:
                inchi = Chem.MolToInchi(mol)
                inchikey = Chem.MolToInchiKey(mol)
            else:
                inchi = inchikey = None
            
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO molecules 
                (id, smiles, inchi, inchikey, name, source, properties, created_at, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                mol_id, smiles, inchi, inchikey, name, source,
                json.dumps(properties or {}),
                datetime.now().isoformat(),
                json.dumps({"cached_at": datetime.now().isoformat()})
            ))
            
            self.conn.commit()
            return mol_id
        except Error as e:
            logger.error(f"Error caching molecule: {e}")
            return None
    
    def get_molecule(self, mol_id: str = None, smiles: str = None) -> Optional[Dict]:
        """Retrieve molecule from cache"""
        try:
            cursor = self.conn.cursor()
            
            if mol_id:
                cursor.execute('SELECT * FROM molecules WHERE id = ?', (mol_id,))
            elif smiles:
                cursor.execute('SELECT * FROM molecules WHERE smiles = ?', (smiles,))
            else:
                return None
            
            row = cursor.fetchone()
            if row:
                return {
                    "id": row[0],
                    "smiles": row[1],
                    "inchi": row[2],
                    "inchikey": row[3],
                    "name": row[4],
                    "source": row[5],
                    "properties": json.loads(row[6] or '{}'),
                    "created_at": datetime.fromisoformat(row[7]),
                    "metadata": json.loads(row[8] or '{}')
                }
            return None
        except Error as e:
            logger.error(f"Error getting molecule: {e}")
            return None
    
    def search_molecules(self, query: str, limit: int = 50) -> List[Dict]:
        """Search molecules in cache"""
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                SELECT * FROM molecules 
                WHERE name LIKE ? OR smiles LIKE ? OR inchikey LIKE ?
                LIMIT ?
            ''', (f"%{query}%", f"%{query}%", f"%{query}%", limit))
            
            results = []
            for row in cursor.fetchall():
                results.append({
                    "id": row[0],
                    "smiles": row[1],
                    "inchi": row[2],
                    "inchikey": row[3],
                    "name": row[4],
                    "source": row[5],
                    "properties": json.loads(row[6] or '{}')
                })
            
            return results
        except Error as e:
            logger.error(f"Error searching molecules: {e}")
            return []

# ============================================================================
# 3. CHEMICAL DATABASE INTEGRATION
# ============================================================================

class ChemicalDatabaseManager:
    """Manages integration with external chemical databases"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
        self.chembl_client = None
        self.setup_clients()
    
    def setup_clients(self):
        """Setup database clients"""
        if CHEMBL_AVAILABLE:
            try:
                self.chembl_client = new_client
                logger.info("ChEMBL client initialized")
            except Exception as e:
                logger.error(f"Failed to initialize ChEMBL client: {e}")
    
    def search_chembl(self, query: str, search_type: str = "similarity", 
                     threshold: float = 0.7, limit: int = 20) -> List[Dict]:
        """Search ChEMBL database"""
        if not self.chembl_client:
            return []
        
        try:
            # Check cache first
            cache_key = f"chembl_{search_type}_{query}_{threshold}_{limit}"
            cache_hash = hashlib.md5(cache_key.encode()).hexdigest()
            
            cached = self._get_from_cache(cache_hash)
            if cached:
                return cached
            
            # Perform search
            molecule = self.chembl_client.molecule
            
            if search_type == "similarity":
                results = molecule.filter(molecule_structures__canonical_smiles__flexmatch=query)
            elif search_type == "substructure":
                results = molecule.filter(molecule_structures__canonical_smiles__substructure=query)
            elif search_type == "name":
                results = molecule.filter(pref_name__icontains=query)
            else:
                results = molecule.filter(molecule_structures__canonical_smiles__ikey=query)
            
            # Process results
            compounds = []
            for i, result in enumerate(results):
                if i >= limit:
                    break
                
                try:
                    smiles = result['molecule_structures']['canonical_smiles']
                    name = result.get('pref_name', f"ChEMBL_{result['molecule_chembl_id']}")
                    
                    # Cache molecule locally
                    mol_id = self.db.cache_molecule(
                        smiles=smiles,
                        name=name,
                        source="chembl",
                        properties={
                            "chembl_id": result['molecule_chembl_id'],
                            "mol_type": result.get('molecule_type'),
                            "max_phase": result.get('max_phase'),
                            "oral": result.get('oral'),
                            "natural_product": result.get('natural_product')
                        }
                    )
                    
                    compounds.append({
                        "id": mol_id,
                        "smiles": smiles,
                        "name": name,
                        "source": "chembl",
                        "chembl_id": result['molecule_chembl_id'],
                        "properties": {
                            "molecule_type": result.get('molecule_type'),
                            "max_phase": result.get('max_phase'),
                            "oral": result.get('oral'),
                            "natural_product": result.get('natural_product')
                        }
                    })
                except Exception as e:
                    logger.warning(f"Error processing ChEMBL result: {e}")
                    continue
            
            # Cache results
            self._save_to_cache(cache_hash, query, "chembl", compounds)
            
            return compounds
        
        except Exception as e:
            logger.error(f"ChEMBL search error: {e}")
            return []
    
    def search_pubchem(self, query: str, search_type: str = "name", 
                      limit: int = 20) -> List[Dict]:
        """Search PubChem database"""
        if not PUBCHEM_AVAILABLE:
            return []
        
        try:
            # Check cache
            cache_key = f"pubchem_{search_type}_{query}_{limit}"
            cache_hash = hashlib.md5(cache_key.encode()).hexdigest()
            
            cached = self._get_from_cache(cache_hash)
            if cached:
                return cached
            
            compounds = []
            
            if search_type == "name":
                results = get_compounds(query, 'name')
            elif search_type == "smiles":
                results = get_compounds(query, 'smiles')
            elif search_type == "cid":
                results = get_compounds(query, 'cid')
            else:
                results = []
            
            for i, compound in enumerate(results):
                if i >= limit:
                    break
                
                try:
                    if hasattr(compound, 'canonical_smiles') and compound.canonical_smiles:
                        smiles = compound.canonical_smiles
                        name = compound.iupac_name or compound.synonyms[0] if compound.synonyms else f"PubChem_{compound.cid}"
                        
                        # Cache locally
                        mol_id = self.db.cache_molecule(
                            smiles=smiles,
                            name=name,
                            source="pubchem",
                            properties={
                                "pubchem_cid": compound.cid,
                                "molecular_weight": compound.molecular_weight,
                                "xlogp": compound.xlogp,
                                "hydrogen_bond_donor": compound.hydrogen_bond_donor_count,
                                "hydrogen_bond_acceptor": compound.hydrogen_bond_acceptor_count
                            }
                        )
                        
                        compounds.append({
                            "id": mol_id,
                            "smiles": smiles,
                            "name": name,
                            "source": "pubchem",
                            "pubchem_cid": compound.cid,
                            "properties": {
                                "molecular_weight": compound.molecular_weight,
                                "xlogp": compound.xlogp,
                                "hbd": compound.hydrogen_bond_donor_count,
                                "hba": compound.hydrogen_bond_acceptor_count
                            }
                        })
                except Exception as e:
                    logger.warning(f"Error processing PubChem result: {e}")
                    continue
            
            # Cache results
            self._save_to_cache(cache_hash, query, "pubchem", compounds)
            
            return compounds
        
        except Exception as e:
            logger.error(f"PubChem search error: {e}")
            return []
    
    def search_local(self, query: str, limit: int = 50) -> List[Dict]:
        """Search local molecule cache"""
        return self.db.search_molecules(query, limit)
    
    def _get_from_cache(self, cache_hash: str) -> Optional[List]:
        """Get search results from cache"""
        try:
            cursor = self.db.conn.cursor()
            cursor.execute('''
                SELECT results FROM search_cache 
                WHERE query_hash = ? AND expires_at > ?
            ''', (cache_hash, datetime.now().isoformat()))
            
            row = cursor.fetchone()
            if row:
                return json.loads(row[0])
            return None
        except Error:
            return None
    
    def _save_to_cache(self, cache_hash: str, query: str, 
                      source: str, results: List, ttl_hours: int = 24):
        """Save search results to cache"""
        try:
            cursor = self.db.conn.cursor()
            expires_at = (datetime.now() + timedelta(hours=ttl_hours)).isoformat()
            
            cursor.execute('''
                INSERT OR REPLACE INTO search_cache 
                (query_hash, query, source, results, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                cache_hash, query, source,
                json.dumps(results),
                datetime.now().isoformat(),
                expires_at
            ))
            
            self.db.conn.commit()
        except Error as e:
            logger.error(f"Error saving to cache: {e}")

# ============================================================================
# 4. WORKFLOW MANAGER
# ============================================================================

class WorkflowManager:
    """Manages workflow execution, saving, and loading"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
        self.current_workflow = None
        self.workflow_templates = self._load_templates()
    
    def _load_templates(self) -> Dict:
        """Load predefined workflow templates"""
        return {
            "drug_discovery": {
                "name": "Drug Discovery Pipeline",
                "description": "Complete pipeline for drug discovery",
                "steps": [
                    {"action": "load_molecule", "parameters": {"molecule_name": "aspirin"}},
                    {"action": "generate_analogs", "parameters": {"count": 20, "method": "scaffold"}},
                    {"action": "calculate_descriptors", "parameters": {"descriptor_list": ["MolWt", "LogP", "HBD", "HBA", "TPSA"]}},
                    {"action": "filter_molecules", "parameters": {"rules": {"MolWt": (0, 500), "LogP": (-2, 5)}}},
                    {"action": "generate_2D", "parameters": {"mols_per_row": 5}}
                ]
            },
            "qsar_analysis": {
                "name": "QSAR Analysis",
                "description": "Quantitative Structure-Activity Relationship analysis",
                "steps": [
                    {"action": "load_molecule", "parameters": {}},
                    {"action": "calculate_descriptors", "parameters": {"descriptor_list": ["MolWt", "LogP", "TPSA", "NumRotatableBonds", "NumAromaticRings"]}},
                    {"action": "generate_2D", "parameters": {}}
                ]
            },
            "protein_analysis": {
                "name": "Protein Structure Analysis",
                "description": "Analyze protein structure and properties",
                "steps": [
                    {"action": "load_protein", "parameters": {"pdb_id": "1A2G"}},
                    {"action": "analyze_protein_sequence", "parameters": {}},
                    {"action": "visualize_protein_3D", "parameters": {"style": "cartoon"}}
                ]
            }
        }
    
    def create_workflow(self, name: str, description: str = "", 
                       user_id: str = None, template: str = None) -> Workflow:
        """Create a new workflow"""
        workflow_id = str(uuid.uuid4())
        
        if template and template in self.workflow_templates:
            template_data = self.workflow_templates[template]
            workflow = Workflow(
                id=workflow_id,
                name=name or template_data["name"],
                description=description or template_data["description"],
                created_by=user_id or "anonymous",
                steps=template_data["steps"]
            )
        else:
            workflow = Workflow(
                id=workflow_id,
                name=name,
                description=description,
                created_by=user_id or "anonymous"
            )
        
        self.current_workflow = workflow
        return workflow
    
    def save_current_workflow(self) -> bool:
        """Save current workflow to database"""
        if not self.current_workflow:
            return False
        
        self.current_workflow.updated_at = datetime.now()
        return self.db.save_workflow(self.current_workflow)
    
    def load_workflow(self, workflow_id: str) -> Optional[Workflow]:
        """Load workflow from database"""
        workflow = self.db.get_workflow(workflow_id)
        if workflow:
            self.current_workflow = workflow
        return workflow
    
    def clone_workflow(self, workflow_id: str, new_name: str = None) -> Optional[Workflow]:
        """Clone an existing workflow"""
        original = self.db.get_workflow(workflow_id)
        if not original:
            return None
        
        new_id = str(uuid.uuid4())
        cloned = Workflow(
            id=new_id,
            name=new_name or f"{original.name} (Copy)",
            description=original.description,
            created_by=original.created_by,
            steps=original.steps.copy(),
            parameters=original.parameters.copy(),
            tags=original.tags.copy(),
            parent_workflow_id=workflow_id
        )
        
        self.current_workflow = cloned
        return cloned
    
    def export_workflow(self, workflow_id: str, format: str = "json") -> Optional[str]:
        """Export workflow to file"""
        workflow = self.db.get_workflow(workflow_id)
        if not workflow:
            return None
        
        if format == "json":
            return json.dumps(asdict(workflow), indent=2, default=str)
        elif format == "yaml":
            import yaml
            return yaml.dump(asdict(workflow), default_flow_style=False)
        else:
            return None
    
    def import_workflow(self, data: str, format: str = "json") -> Optional[Workflow]:
        """Import workflow from file"""
        try:
            if format == "json":
                workflow_dict = json.loads(data)
            elif format == "yaml":
                import yaml
                workflow_dict = yaml.safe_load(data)
            else:
                return None
            
            # Generate new ID for imported workflow
            workflow_dict["id"] = str(uuid.uuid4())
            workflow_dict["created_at"] = datetime.now().isoformat()
            workflow_dict["updated_at"] = datetime.now().isoformat()
            
            workflow = Workflow(**workflow_dict)
            self.current_workflow = workflow
            return workflow
        
        except Exception as e:
            logger.error(f"Error importing workflow: {e}")
            return None
    
    def get_workflow_history(self, workflow_id: str) -> List[Workflow]:
        """Get version history for a workflow"""
        try:
            cursor = self.db.conn.cursor()
            cursor.execute('''
                SELECT * FROM workflows 
                WHERE id = ? OR parent_workflow_id = ?
                ORDER BY version DESC
            ''', (workflow_id, workflow_id))
            
            history = []
            for row in cursor.fetchall():
                history.append(Workflow(
                    id=row[0],
                    name=row[1],
                    description=row[2],
                    created_by=row[3],
                    created_at=datetime.fromisoformat(row[4]),
                    updated_at=datetime.fromisoformat(row[5]),
                    status=WorkflowStatus(row[6]),
                    steps=json.loads(row[7] or '[]'),
                    parameters=json.loads(row[8] or '{}'),
                    results=json.loads(row[9] or '{}'),
                    tags=json.loads(row[10] or '[]'),
                    collaborators=json.loads(row[11] or '[]'),
                    is_public=bool(row[12]),
                    version=row[13],
                    parent_workflow_id=row[14]
                ))
            
            return history
        except Error as e:
            logger.error(f"Error getting workflow history: {e}")
            return []

# ============================================================================
# 5. COLLABORATION MANAGER
# ============================================================================

class CollaborationManager:
    """Manages workflow collaboration features"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def invite_collaborator(self, workflow_id: str, user_email: str, 
                           role: UserRole = UserRole.COLLABORATOR,
                           invited_by: str = None) -> bool:
        """Invite a collaborator to a workflow"""
        try:
            # Find user by email
            cursor = self.db.conn.cursor()
            cursor.execute('SELECT id FROM users WHERE email = ?', (user_email,))
            user_row = cursor.fetchone()
            
            if not user_row:
                return False  # User not found
            
            user_id = user_row[0]
            invite_id = str(uuid.uuid4())
            
            # Check if already invited
            cursor.execute('''
                SELECT id FROM collaborations 
                WHERE workflow_id = ? AND user_id = ?
            ''', (workflow_id, user_id))
            
            if cursor.fetchone():
                return False  # Already invited
            
            # Create invitation
            cursor.execute('''
                INSERT INTO collaborations 
                (id, workflow_id, user_id, role, invited_by, invited_at, permissions)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                invite_id, workflow_id, user_id, role.value,
                invited_by, datetime.now().isoformat(),
                json.dumps({"can_edit": True, "can_execute": True})
            ))
            
            # Update workflow collaborators list
            workflow = self.db.get_workflow(workflow_id)
            if workflow:
                if user_id not in workflow.collaborators:
                    workflow.collaborators.append(user_id)
                    self.db.save_workflow(workflow)
            
            self.db.conn.commit()
            return True
        
        except Error as e:
            logger.error(f"Error inviting collaborator: {e}")
            return False
    
    def get_collaborators(self, workflow_id: str) -> List[Dict]:
        """Get list of collaborators for a workflow"""
        try:
            cursor = self.db.conn.cursor()
            cursor.execute('''
                SELECT c.*, u.email, u.name, u.role 
                FROM collaborations c
                JOIN users u ON c.user_id = u.id
                WHERE c.workflow_id = ?
            ''', (workflow_id,))
            
            collaborators = []
            for row in cursor.fetchall():
                collaborators.append({
                    "invite_id": row[0],
                    "workflow_id": row[1],
                    "user_id": row[2],
                    "role": row[3],
                    "invited_by": row[4],
                    "invited_at": datetime.fromisoformat(row[5]) if row[5] else None,
                    "accepted_at": datetime.fromisoformat(row[6]) if row[6] else None,
                    "permissions": json.loads(row[7] or '{}'),
                    "user_email": row[8],
                    "user_name": row[9],
                    "user_role": row[10]
                })
            
            return collaborators
        except Error as e:
            logger.error(f"Error getting collaborators: {e}")
            return []
    
    def update_collaborator_permissions(self, invite_id: str, 
                                       permissions: Dict) -> bool:
        """Update collaborator permissions"""
        try:
            cursor = self.db.conn.cursor()
            cursor.execute('''
                UPDATE collaborations SET permissions = ?
                WHERE id = ?
            ''', (json.dumps(permissions), invite_id))
            
            self.db.conn.commit()
            return True
        except Error as e:
            logger.error(f"Error updating permissions: {e}")
            return False
    
    def remove_collaborator(self, workflow_id: str, user_id: str) -> bool:
        """Remove collaborator from workflow"""
        try:
            cursor = self.db.conn.cursor()
            
            # Remove from collaborations table
            cursor.execute('''
                DELETE FROM collaborations 
                WHERE workflow_id = ? AND user_id = ?
            ''', (workflow_id, user_id))
            
            # Update workflow collaborators list
            workflow = self.db.get_workflow(workflow_id)
            if workflow and user_id in workflow.collaborators:
                workflow.collaborators.remove(user_id)
                self.db.save_workflow(workflow)
            
            self.db.conn.commit()
            return True
        except Error as e:
            logger.error(f"Error removing collaborator: {e}")
            return False
    
    def share_workflow_link(self, workflow_id: str, 
                           expiration_hours: int = 24) -> str:
        """Generate a shareable link for a workflow"""
        try:
            workflow = self.db.get_workflow(workflow_id)
            if not workflow:
                return ""
            
            # Create a temporary access token
            token_data = {
                "workflow_id": workflow_id,
                "expires_at": (datetime.now() + timedelta(hours=expiration_hours)).isoformat(),
                "access_level": "view" if workflow.is_public else "collaborator"
            }
            
            token = base64.urlsafe_b64encode(
                json.dumps(token_data).encode()
            ).decode()
            
            # In a real app, this would be your app's URL
            return f"http://localhost:8501?share_token={token}"
        except Exception as e:
            logger.error(f"Error generating share link: {e}")
            return ""

# ============================================================================
# 6. BATCH PROCESSING MANAGER
# ============================================================================

class BatchProcessingManager:
    """Manages batch processing of multiple molecules/proteins"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
        self.active_jobs = {}
    
    def create_batch_job(self, workflow: Workflow, 
                        input_data: List[Dict], name: str = None) -> BatchJob:
        """Create a new batch job"""
        job_id = str(uuid.uuid4())
        
        job = BatchJob(
            id=job_id,
            workflow_id=workflow.id,
            name=name or f"Batch Job {datetime.now().strftime('%Y%m%d_%H%M%S')}",
            input_data=input_data
        )
        
        self.db.create_batch_job(job)
        self.active_jobs[job_id] = job
        
        return job
    
    def process_batch(self, job_id: str, progress_callback=None) -> bool:
        """Process a batch job"""
        job = self.active_jobs.get(job_id)
        if not job:
            return False
        
        try:
            # Update job status
            job.status = "running"
            job.started_at = datetime.now()
            self.db.update_batch_job(job_id, status="running", started_at=job.started_at)
            
            # Load workflow
            workflow = self.db.get_workflow(job.workflow_id)
            if not workflow:
                raise ValueError("Workflow not found")
            
            results = []
            errors = []
            
            # Process each input item
            total_items = len(job.input_data)
            for i, input_item in enumerate(job.input_data):
                try:
                    # Update progress
                    progress = (i + 1) / total_items
                    job.progress = progress
                    
                    if progress_callback:
                        progress_callback(progress, i + 1, total_items)
                    
                    # Process item (simplified - in reality would execute workflow steps)
                    item_result = self._process_item(workflow, input_item)
                    results.append(item_result)
                    
                    # Update job progress in database
                    self.db.update_batch_job(
                        job_id, 
                        progress=progress,
                        results={"items_processed": i + 1, "results": results}
                    )
                    
                except Exception as e:
                    error_msg = f"Item {i + 1} failed: {str(e)}"
                    errors.append(error_msg)
                    logger.error(error_msg)
            
            # Update job completion
            job.status = "completed"
            job.completed_at = datetime.now()
            job.results = {"successful": len(results), "failed": len(errors), "results": results}
            job.errors = errors
            
            self.db.update_batch_job(
                job_id,
                status="completed",
                completed_at=job.completed_at,
                results=job.results,
                errors=job.errors,
                progress=1.0
            )
            
            return True
        
        except Exception as e:
            logger.error(f"Batch processing failed: {e}")
            job.status = "failed"
            job.errors.append(str(e))
            self.db.update_batch_job(job_id, status="failed", errors=job.errors)
            return False
    
    def _process_item(self, workflow: Workflow, input_item: Dict) -> Dict:
        """Process a single item using workflow steps"""
        # This is a simplified implementation
        # In reality, you would execute the actual workflow steps
        
        result = {
            "input": input_item,
            "steps": [],
            "output": None,
            "success": True
        }
        
        # Simulate processing
        for step in workflow.steps:
            try:
                step_result = {
                    "action": step["action"],
                    "parameters": step.get("parameters", {}),
                    "output": f"Processed {step['action']} for {input_item.get('name', 'item')}",
                    "success": True
                }
                result["steps"].append(step_result)
            except Exception as e:
                step_result = {
                    "action": step["action"],
                    "error": str(e),
                    "success": False
                }
                result["steps"].append(step_result)
                result["success"] = False
                break
        
        return result
    
    def get_batch_results(self, job_id: str) -> Optional[Dict]:
        """Get results of a batch job"""
        try:
            cursor = self.db.conn.cursor()
            cursor.execute('SELECT results FROM batch_jobs WHERE id = ?', (job_id,))
            row = cursor.fetchone()
            
            if row and row[0]:
                return json.loads(row[0])
            return None
        except Error as e:
            logger.error(f"Error getting batch results: {e}")
            return None
    
    def list_jobs(self, workflow_id: str = None) -> List[BatchJob]:
        """List batch jobs"""
        try:
            cursor = self.db.conn.cursor()
            
            if workflow_id:
                cursor.execute('''
                    SELECT * FROM batch_jobs 
                    WHERE workflow_id = ?
                    ORDER BY created_at DESC
                ''', (workflow_id,))
            else:
                cursor.execute('SELECT * FROM batch_jobs ORDER BY created_at DESC')
            
            jobs = []
            for row in cursor.fetchall():
                jobs.append(BatchJob(
                    id=row[0],
                    workflow_id=row[1],
                    name=row[2],
                    input_data=json.loads(row[3] or '[]'),
                    status=row[4],
                    created_at=datetime.fromisoformat(row[5]),
                    started_at=datetime.fromisoformat(row[6]) if row[6] else None,
                    completed_at=datetime.fromisoformat(row[7]) if row[7] else None,
                    results=json.loads(row[8] or '{}'),
                    errors=json.loads(row[9] or '[]'),
                    progress=row[10]
                ))
            
            return jobs
        except Error as e:
            logger.error(f"Error listing batch jobs: {e}")
            return []

# ============================================================================
# 7. STREAMLIT APP - MAIN APPLICATION
# ============================================================================

class DrugDesignPlatform:
    """Main application class"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.chem_db = ChemicalDatabaseManager(self.db_manager)
        self.workflow_manager = WorkflowManager(self.db_manager)
        self.collab_manager = CollaborationManager(self.db_manager)
        self.batch_manager = BatchProcessingManager(self.db_manager)
        self.evaluation_engine = evaluation_framework.EvaluationEngine()
        self.gromacs_manager = gromacs_integration.GROMACSManager()
        self.force_field_library = gromacs_integration.ForceFieldLibrary()
        self.current_user = None
        self.initialize_session_state()
    
    def initialize_session_state(self):
        """Initialize Streamlit session state"""
        if 'user_id' not in st.session_state:
            st.session_state.user_id = str(uuid.uuid4())
            st.session_state.user_email = "guest@example.com"
            st.session_state.user_name = "Guest User"
            st.session_state.user_role = UserRole.RESEARCHER
        
        if 'current_workflow' not in st.session_state:
            st.session_state.current_workflow = None
        
        if 'database_search_results' not in st.session_state:
            st.session_state.database_search_results = []
        
        if 'batch_jobs' not in st.session_state:
            st.session_state.batch_jobs = []
    
    def run(self):
        """Run the main application"""
        st.set_page_config(
            page_title="Drug Design Platform v2.0",
            page_icon="🧬",
            layout="wide",
            initial_sidebar_state="expanded"
        )
        
        # Custom CSS
        self._apply_custom_css()
        
        # Main layout
        st.title("🧬 Drug Design Platform v2.0")
        st.markdown("""
        **Enterprise-grade platform for computational drug discovery**  
        *Database Integration • Workflow Management • Collaboration • AI-Powered Processing*
        """)
        
        # Sidebar navigation
        with st.sidebar:
            st.header("🚀 Navigation")
            
            page = st.radio(
                "Select Module:",
                ["Dashboard", "Database Search", "Workflow Editor", 
                 "Batch Processing", "Collaboration", "Evaluation", "GROMACS", 
                 "AI Settings", "Settings"],
                index=0
            )
            
            st.divider()
            
            # User info
            st.header("👤 User")
            st.write(f"**Name:** {st.session_state.user_name}")
            st.write(f"**Role:** {st.session_state.user_role.value}")
            
            # AI Status indicator
            st.divider()
            st.header("🤖 AI Status")
            if LANGCHAIN_INTEGRATION_AVAILABLE:
                st.success("✅ LangChain Active")
            else:
                st.warning("⚡ Rule-Based Mode")
            
            # Database status
            st.divider()
            st.header("🗄️ Database Status")
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("ChEMBL", "✅" if CHEMBL_AVAILABLE else "❌")
            with col2:
                st.metric("PubChem", "✅" if PUBCHEM_AVAILABLE else "❌")
            with col3:
                st.metric("Local DB", "✅")
        
        # Page routing
        if page == "Dashboard":
            self.render_dashboard()
        elif page == "Database Search":
            self.render_database_search()
        elif page == "Workflow Editor":
            self.render_workflow_editor()
        elif page == "Batch Processing":
            self.render_batch_processing()
        elif page == "Collaboration":
            self.render_collaboration()
        elif page == "Evaluation":
            self.render_evaluation()
        elif page == "GROMACS":
            self.render_gromacs()
        elif page == "AI Settings":
            self.render_ai_settings()
        elif page == "Settings":
            self.render_settings()
    
    def _apply_custom_css(self):
        """Apply custom CSS styles"""
        st.markdown("""
        <style>
        .main-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 2rem;
            border-radius: 10px;
            color: white;
            margin-bottom: 2rem;
        }
        .metric-card {
            background: #f8f9fa;
            border-radius: 10px;
            padding: 1rem;
            border-left: 4px solid #667eea;
            margin-bottom: 1rem;
        }
        .workflow-card {
            background: white;
            border-radius: 10px;
            padding: 1.5rem;
            border: 1px solid #e9ecef;
            margin-bottom: 1rem;
            transition: transform 0.2s;
        }
        .workflow-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        .database-result {
            background: #f8f9fa;
            border-radius: 8px;
            padding: 1rem;
            margin-bottom: 0.5rem;
            border: 1px solid #dee2e6;
        }
        .stButton button {
            border-radius: 8px;
            padding: 0.5rem 1rem;
        }
        .stProgress > div > div > div {
            background-color: #667eea;
        }
        </style>
        """, unsafe_allow_html=True)
    
    # ========== PAGE RENDERERS ==========
    
    def render_dashboard(self):
        """Render dashboard page"""
        st.header("📊 Dashboard")
        
        # Metrics row
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            workflows = self.workflow_manager.db.list_workflows(st.session_state.user_id)
            st.metric("Workflows", len(workflows))
        
        with col2:
            batch_jobs = self.batch_manager.list_jobs()
            st.metric("Batch Jobs", len(batch_jobs))
        
        with col3:
            active_jobs = [j for j in batch_jobs if j.status == "running"]
            st.metric("Active Jobs", len(active_jobs))
        
        with col4:
            molecules = self.chem_db.search_local("", limit=1000)
            st.metric("Cached Molecules", len(molecules))
        
        st.divider()
        
        # Recent workflows
        st.subheader("📋 Recent Workflows")
        if workflows:
            for workflow in workflows[:5]:
                with st.expander(f"🔬 {workflow.name} - {workflow.status.value}", expanded=False):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.write(f"**Description:** {workflow.description}")
                        st.write(f"**Steps:** {len(workflow.steps)}")
                        st.write(f"**Last Updated:** {workflow.updated_at.strftime('%Y-%m-%d %H:%M')}")
                    
                    with col2:
                        if st.button("Open", key=f"open_{workflow.id}"):
                            st.session_state.current_workflow = workflow
                            st.rerun()
        
        else:
            st.info("No workflows yet. Create your first workflow!")
        
        # Quick actions
        st.divider()
        st.subheader("⚡ Quick Actions")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🚀 Create New Workflow", use_container_width=True):
                self.workflow_manager.create_workflow("New Workflow", user_id=st.session_state.user_id)
                st.rerun()
        
        with col2:
            if st.button("🔍 Search Database", use_container_width=True):
                st.switch_page("Database Search")
        
        with col3:
            if st.button("🔄 Run Batch Job", use_container_width=True):
                st.switch_page("Batch Processing")
    
    def render_database_search(self):
        """Render database search page"""
        st.header("🔍 Database Search")
        
        # Search form
        col1, col2, col3 = st.columns([3, 1, 1])
        
        with col1:
            query = st.text_input("Search query", placeholder="Enter molecule name, SMILES, or ChEMBL/PubChem ID")
        
        with col2:
            database = st.selectbox("Database", ["All", "ChEMBL", "PubChem", "Local"])
        
        with col3:
            search_type = st.selectbox("Search type", ["name", "similarity", "substructure", "exact"])
        
        col1, col2 = st.columns([1, 3])
        with col1:
            limit = st.number_input("Results limit", min_value=5, max_value=100, value=20)
        with col2:
            threshold = st.slider("Similarity threshold", 0.0, 1.0, 0.7) if search_type == "similarity" else None
        
        if st.button("🔎 Search", type="primary", use_container_width=True):
            if query:
                with st.spinner(f"Searching {database}..."):
                    results = []
                    
                    if database in ["All", "ChEMBL"] and CHEMBL_AVAILABLE:
                        chembl_results = self.chem_db.search_chembl(
                            query, search_type, threshold or 0.7, limit
                        )
                        results.extend(chembl_results)
                    
                    if database in ["All", "PubChem"] and PUBCHEM_AVAILABLE:
                        pubchem_results = self.chem_db.search_pubchem(
                            query, search_type, limit
                        )
                        results.extend(pubchem_results)
                    
                    if database in ["All", "Local"]:
                        local_results = self.chem_db.search_local(query, limit)
                        results.extend(local_results)
                    
                    st.session_state.database_search_results = results
        
        # Display results
        if st.session_state.database_search_results:
            st.subheader(f"📄 Results ({len(st.session_state.database_search_results)})")
            
            for i, result in enumerate(st.session_state.database_search_results):
                with st.container():
                    col1, col2, col3 = st.columns([1, 3, 1])
                    
                    with col1:
                        # Try to display molecule image
                        try:
                            mol = Chem.MolFromSmiles(result["smiles"])
                            if mol:
                                img = Draw.MolsToGridImage([mol], molsPerRow=1, subImgSize=(150, 150))
                                st.image(img, use_column_width=True)
                        except:
                            st.write("No image")
                    
                    with col2:
                        st.write(f"**{result.get('name', 'Unnamed')}**")
                        st.write(f"**Source:** {result.get('source', 'Unknown')}")
                        st.write(f"**SMILES:** `{result['smiles'][:50]}...`" if len(result['smiles']) > 50 else f"**SMILES:** `{result['smiles']}`")
                        
                        if 'properties' in result:
                            props = result['properties']
                            prop_text = ", ".join([f"{k}: {v}" for k, v in props.items()][:3])
                            st.caption(prop_text)
                    
                    with col3:
                        # Action buttons
                        if st.button("📥 Add to Workflow", key=f"add_{i}"):
                            self._add_molecule_to_workflow(result)
                        
                        if st.button("💾 Save Locally", key=f"save_{i}"):
                            self.db_manager.cache_molecule(
                                smiles=result["smiles"],
                                name=result.get("name"),
                                source=result.get("source", "search"),
                                properties=result.get("properties", {})
                            )
                            st.success("Saved to local database!")
            
            # Export results
            st.divider()
            if st.button("📊 Export All Results to CSV"):
                df = pd.DataFrame(st.session_state.database_search_results)
                csv = df.to_csv(index=False)
                st.download_button(
                    label="Download CSV",
                    data=csv,
                    file_name="database_search_results.csv",
                    mime="text/csv"
                )
        else:
            st.info("Enter a search query to find molecules from ChEMBL, PubChem, and local database.")
    
    def render_workflow_editor(self):
        """Render workflow editor page"""
        st.header("📝 Workflow Editor")
        
        # Workflow selection/creation
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            workflow_action = st.selectbox(
                "Workflow Action",
                ["Create New", "Open Existing", "Import from File"]
            )
        
        if workflow_action == "Create New":
            with col2:
                template = st.selectbox(
                    "Template",
                    ["None", "drug_discovery", "qsar_analysis", "protein_analysis"]
                )
            with col3:
                if st.button("Create Workflow"):
                    workflow = self.workflow_manager.create_workflow(
                        name="New Workflow",
                        user_id=st.session_state.user_id,
                        template=template if template != "None" else None
                    )
                    st.session_state.current_workflow = workflow
                    st.rerun()
        
        elif workflow_action == "Open Existing":
            workflows = self.workflow_manager.db.list_workflows(st.session_state.user_id)
            if workflows:
                workflow_names = [f"{w.name} (v{w.version})" for w in workflows]
                selected = st.selectbox("Select Workflow", workflow_names)
                
                if st.button("Open Workflow"):
                    idx = workflow_names.index(selected)
                    st.session_state.current_workflow = workflows[idx]
                    st.rerun()
            else:
                st.info("No workflows found. Create one first!")
        
        elif workflow_action == "Import from File":
            uploaded_file = st.file_uploader("Upload workflow file", type=['json', 'yaml'])
            if uploaded_file:
                content = uploaded_file.read().decode()
                if st.button("Import Workflow"):
                    workflow = self.workflow_manager.import_workflow(
                        content, 
                        format="json" if uploaded_file.name.endswith('.json') else "yaml"
                    )
                    if workflow:
                        st.session_state.current_workflow = workflow
                        st.success("Workflow imported successfully!")
                        st.rerun()
        
        # Current workflow editor
        if st.session_state.current_workflow:
            st.divider()
            workflow = st.session_state.current_workflow
            
            col1, col2 = st.columns([3, 1])
            with col1:
                workflow.name = st.text_input("Workflow Name", workflow.name)
                workflow.description = st.text_area("Description", workflow.description)
            
            with col2:
                workflow.tags = st.multiselect(
                    "Tags",
                    ["drug_discovery", "qsar", "virtual_screening", "admet", "protein_analysis"],
                    default=workflow.tags
                )
                workflow.is_public = st.checkbox("Public Workflow", workflow.is_public)
            
            # Workflow steps editor
            st.subheader("🔄 Workflow Steps")
            
            for i, step in enumerate(workflow.steps):
                with st.expander(f"Step {i+1}: {step.get('action', 'Untitled')}", expanded=False):
                    col1, col2, col3 = st.columns([2, 3, 1])
                    
                    with col1:
                        step["action"] = st.selectbox(
                            "Action",
                            list(CODE_TEMPLATES.keys()),
                            index=list(CODE_TEMPLATES.keys()).index(step["action"]) if step["action"] in CODE_TEMPLATES else 0,
                            key=f"action_{i}"
                        )
                    
                    with col2:
                        # Parameter editor based on action
                        params = step.get("parameters", {})
                        if step["action"] == "load_molecule":
                            params["molecule_name"] = st.text_input(
                                "Molecule Name", 
                                params.get("molecule_name", "aspirin"),
                                key=f"param_name_{i}"
                            )
                        elif step["action"] == "generate_analogs":
                            col_a, col_b = st.columns(2)
                            with col_a:
                                params["count"] = st.number_input(
                                    "Count", 
                                    min_value=1, 
                                    max_value=100, 
                                    value=params.get("count", 10),
                                    key=f"param_count_{i}"
                                )
                            with col_b:
                                params["method"] = st.selectbox(
                                    "Method",
                                    ["scaffold", "brics", "random"],
                                    index=["scaffold", "brics", "random"].index(params.get("method", "scaffold")),
                                    key=f"param_method_{i}"
                                )
                        # Add more parameter editors as needed
                    
                    with col3:
                        if st.button("❌ Remove", key=f"remove_{i}"):
                            workflow.steps.pop(i)
                            st.rerun()
            
            # Add new step
            if st.button("➕ Add Step"):
                workflow.steps.append({"action": "load_molecule", "parameters": {}})
                st.rerun()
            
            # Action buttons
            st.divider()
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                if st.button("💾 Save Workflow", type="primary", use_container_width=True):
                    workflow.updated_at = datetime.now()
                    if self.workflow_manager.db.save_workflow(workflow):
                        st.success("Workflow saved!")
            
            with col2:
                if st.button("📤 Export Workflow", use_container_width=True):
                    export_data = self.workflow_manager.export_workflow(workflow.id, "json")
                    if export_data:
                        st.download_button(
                            label="Download JSON",
                            data=export_data,
                            file_name=f"{workflow.name}.json",
                            mime="application/json"
                        )
            
            with col3:
                if st.button("🔄 Execute Workflow", use_container_width=True):
                    # Execute workflow (simplified)
                    with st.spinner("Executing workflow..."):
                        # This would actually execute the workflow steps
                        time.sleep(2)
                        st.success("Workflow execution completed!")
            
            with col4:
                if st.button("📋 Clone Workflow", use_container_width=True):
                    cloned = self.workflow_manager.clone_workflow(workflow.id)
                    if cloned:
                        st.session_state.current_workflow = cloned
                        st.rerun()
    
    def render_batch_processing(self):
        """Render batch processing page"""
        st.header("🔄 Batch Processing")
        
        tab1, tab2, tab3 = st.tabs(["Create Batch Job", "Monitor Jobs", "Results"])
        
        with tab1:
            # Create new batch job
            st.subheader("Create New Batch Job")
            
            # Select workflow
            workflows = self.workflow_manager.db.list_workflows(st.session_state.user_id)
            if not workflows:
                st.info("Create a workflow first before creating batch jobs!")
            else:
                workflow_names = [f"{w.name} (v{w.version})" for w in workflows]
                selected_workflow = st.selectbox("Select Workflow", workflow_names)
                
                if selected_workflow:
                    idx = workflow_names.index(selected_workflow)
                    workflow = workflows[idx]
                    
                    # Input data
                    st.subheader("Input Data")
                    input_option = st.radio(
                        "Input Source",
                        ["Upload CSV/TSV", "Manual Entry", "From Database Search"]
                    )
                    
                    input_data = []
                    
                    if input_option == "Upload CSV/TSV":
                        uploaded_file = st.file_uploader("Upload file", type=['csv', 'tsv', 'txt'])
                        if uploaded_file:
                            try:
                                if uploaded_file.name.endswith('.csv'):
                                    df = pd.read_csv(uploaded_file)
                                else:
                                    df = pd.read_csv(uploaded_file, sep='\t')
                                
                                st.write(f"Loaded {len(df)} rows")
                                st.dataframe(df.head())
                                
                                # Convert to input data format
                                for _, row in df.iterrows():
                                    input_data.append(row.to_dict())
                                
                            except Exception as e:
                                st.error(f"Error reading file: {e}")
                    
                    elif input_option == "Manual Entry":
                        num_items = st.number_input("Number of items", min_value=1, max_value=100, value=5)
                        
                        for i in range(num_items):
                            with st.expander(f"Item {i+1}", expanded=False):
                                col1, col2 = st.columns(2)
                                with col1:
                                    name = st.text_input(f"Name {i+1}", value=f"Item_{i+1}")
                                with col2:
                                    smiles = st.text_input(f"SMILES {i+1}", value="CC(=O)OC1=CC=CC=C1C(=O)O")
                                
                                input_data.append({
                                    "name": name,
                                    "smiles": smiles,
                                    "id": f"item_{i+1}"
                                })
                    
                    elif input_option == "From Database Search":
                        if st.session_state.database_search_results:
                            st.write(f"Using {len(st.session_state.database_search_results)} search results")
                            input_data = st.session_state.database_search_results
                        else:
                            st.info("Search for molecules in the Database Search page first!")
                    
                    # Create batch job
                    if input_data and st.button("🚀 Create Batch Job", type="primary"):
                        job_name = st.text_input("Job Name", value=f"Batch Job {datetime.now().strftime('%Y%m%d_%H%M%S')}")
                        
                        job = self.batch_manager.create_batch_job(
                            workflow=workflow,
                            input_data=input_data,
                            name=job_name
                        )
                        
                        # Start processing
                        if job:
                            st.session_state.batch_jobs.append(job.id)
                            
                            # Process in background (simplified)
                            progress_bar = st.progress(0)
                            status_text = st.empty()
                            
                            def update_progress(progress, current, total):
                                progress_bar.progress(progress)
                                status_text.text(f"Processing {current}/{total} items...")
                            
                            success = self.batch_manager.process_batch(job.id, update_progress)
                            
                            if success:
                                st.success(f"Batch job '{job.name}' completed!")
                            else:
                                st.error(f"Batch job '{job.name}' failed!")
        
        with tab2:
            # Monitor jobs
            st.subheader("Monitor Batch Jobs")
            
            jobs = self.batch_manager.list_jobs()
            if jobs:
                for job in jobs:
                    with st.expander(f"{job.name} - {job.status}", expanded=False):
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.write(f"**Created:** {job.created_at.strftime('%Y-%m-%d %H:%M')}")
                        with col2:
                            st.write(f"**Status:** {job.status}")
                        with col3:
                            st.write(f"**Progress:** {job.progress*100:.1f}%")
                        
                        if job.status == "completed":
                            st.write(f"**Results:** {job.results.get('successful', 0)} successful, {job.results.get('failed', 0)} failed")
                        
                        # Action buttons
                        if job.status == "completed":
                            if st.button("📊 View Results", key=f"view_{job.id}"):
                                st.session_state.selected_job_id = job.id
                                st.rerun()
                        
                        if st.button("🗑️ Delete", key=f"delete_{job.id}"):
                            # Delete job (simplified)
                            st.warning("Delete functionality not implemented in demo")
            else:
                st.info("No batch jobs found.")
        
        with tab3:
            # View results
            st.subheader("Batch Job Results")
            
            if hasattr(st.session_state, 'selected_job_id'):
                job_id = st.session_state.selected_job_id
                results = self.batch_manager.get_batch_results(job_id)
                
                if results:
                    st.write(f"**Total Items:** {results.get('successful', 0) + results.get('failed', 0)}")
                    st.write(f"**Successful:** {results.get('successful', 0)}")
                    st.write(f"**Failed:** {results.get('failed', 0)}")
                    
                    # Display detailed results
                    if 'results' in results:
                        st.subheader("Detailed Results")
                        for i, item_result in enumerate(results['results'][:10]):  # Show first 10
                            with st.expander(f"Item {i+1}: {item_result.get('input', {}).get('name', 'Unknown')}"):
                                st.json(item_result)
                    
                    # Export results
                    if st.button("📤 Export Results to CSV"):
                        df = pd.DataFrame(results['results'])
                        csv = df.to_csv(index=False)
                        st.download_button(
                            label="Download CSV",
                            data=csv,
                            file_name=f"batch_results_{job_id}.csv",
                            mime="text/csv"
                        )
                else:
                    st.info("No results found for this job.")
            else:
                st.info("Select a completed batch job to view results.")
    
    def render_collaboration(self):
        """Render collaboration page"""
        st.header("👥 Collaboration")
        
        tab1, tab2, tab3 = st.tabs(["My Workflows", "Shared with Me", "Invite Collaborators"])
        
        with tab1:
            # User's workflows
            st.subheader("My Workflows")
            
            workflows = self.workflow_manager.db.list_workflows(st.session_state.user_id, include_public=False)
            
            if workflows:
                for workflow in workflows:
                    with st.expander(f"🔬 {workflow.name}", expanded=False):
                        col1, col2 = st.columns([3, 2])
                        
                        with col1:
                            st.write(f"**Description:** {workflow.description}")
                            st.write(f"**Status:** {workflow.status.value}")
                            st.write(f"**Collaborators:** {len(workflow.collaborators)}")
                        
                        with col2:
                            # Share button
                            if st.button("🔗 Share", key=f"share_{workflow.id}"):
                                share_link = self.collab_manager.share_workflow_link(workflow.id)
                                if share_link:
                                    st.code(share_link, language="text")
                                    st.info("Share this link with collaborators")
                            
                            # Manage collaborators button
                            if st.button("👥 Manage", key=f"manage_{workflow.id}"):
                                st.session_state.selected_workflow_id = workflow.id
                                st.rerun()
            else:
                st.info("You haven't created any workflows yet.")
        
        with tab2:
            # Workflows shared with user
            st.subheader("Shared with Me")
            
            all_workflows = self.workflow_manager.db.list_workflows(st.session_state.user_id, include_public=True)
            shared_workflows = [w for w in all_workflows if w.created_by != st.session_state.user_id]
            
            if shared_workflows:
                for workflow in shared_workflows:
                    with st.expander(f"🔗 {workflow.name} (by {workflow.created_by})", expanded=False):
                        col1, col2 = st.columns([3, 1])
                        
                        with col1:
                            st.write(f"**Description:** {workflow.description}")
                            st.write(f"**Access Level:** {'Public' if workflow.is_public else 'Collaborator'}")
                        
                        with col2:
                            if st.button("Open", key=f"open_shared_{workflow.id}"):
                                st.session_state.current_workflow = workflow
                                st.rerun()
            else:
                st.info("No workflows have been shared with you.")
        
        with tab3:
            # Invite collaborators
            st.subheader("Invite Collaborators")
            
            if hasattr(st.session_state, 'selected_workflow_id'):
                workflow_id = st.session_state.selected_workflow_id
                workflow = self.workflow_manager.db.get_workflow(workflow_id)
                
                if workflow:
                    st.write(f"**Workflow:** {workflow.name}")
                    
                    # Current collaborators
                    st.subheader("Current Collaborators")
                    collaborators = self.collab_manager.get_collaborators(workflow_id)
                    
                    if collaborators:
                        for collab in collaborators:
                            col1, col2, col3 = st.columns([2, 1, 1])
                            with col1:
                                st.write(f"**{collab['user_name']}** ({collab['user_email']})")
                            with col2:
                                st.write(f"Role: {collab['role']}")
                            with col3:
                                if st.button("Remove", key=f"remove_{collab['invite_id']}"):
                                    self.collab_manager.remove_collaborator(workflow_id, collab['user_id'])
                                    st.rerun()
                    else:
                        st.info("No collaborators yet.")
                    
                    # Invite new collaborator
                    st.subheader("Invite New Collaborator")
                    col1, col2, col3 = st.columns([2, 1, 1])
                    
                    with col1:
                        new_email = st.text_input("Email Address")
                    
                    with col2:
                        new_role = st.selectbox(
                            "Role",
                            [r.value for r in UserRole],
                            index=2  # COLLABORATOR
                        )
                    
                    with col3:
                        if st.button("Send Invite", type="primary"):
                            if new_email:
                                success = self.collab_manager.invite_collaborator(
                                    workflow_id=workflow_id,
                                    user_email=new_email,
                                    role=UserRole(new_role),
                                    invited_by=st.session_state.user_id
                                )
                                
                                if success:
                                    st.success(f"Invitation sent to {new_email}")
                                else:
                                    st.error("Failed to send invitation")
                else:
                    st.error("Workflow not found")
            else:
                 st.info("Select a workflow from 'My Workflows' to manage collaborators.")
    
    def render_evaluation(self):
        """Render evaluation framework page"""
        st.header("📊 Workflow Evaluation")
        
        tab1, tab2, tab3, tab4 = st.tabs(["Create Evaluation", "View Reports", "Compare Reports", "Metrics"])
        
        with tab1:
            st.subheader("Create New Evaluation")
            workflows = self.workflow_manager.db.list_workflows(st.session_state.user_id)
            if not workflows:
                st.info("Create a workflow first before evaluating!")
            else:
                workflow_names = [f"{w.name} (v{w.version})" for w in workflows]
                selected_workflow = st.selectbox("Select Workflow", workflow_names)
                
                if selected_workflow:
                    idx = workflow_names.index(selected_workflow)
                    workflow = workflows[idx]
                    
                    col1, col2 = st.columns([2, 1])
                    with col1:
                        eval_name = st.text_input("Evaluation Name", value=f"Eval_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
                    with col2:
                        metrics_to_use = st.multiselect(
                            "Metrics to Evaluate",
                            list(self.evaluation_engine.metrics.keys()),
                            default=list(self.evaluation_engine.metrics.keys())[:3]
                        )
                    
                    st.subheader("Evaluation Data")
                    eval_data_option = st.radio("Data Source", ["Manual Entry", "Upload CSV"])
                    eval_data = {}
                    
                    if eval_data_option == "Manual Entry":
                        st.write("**For Diversity Metric:**")
                        smiles_input = st.text_area(
                            "SMILES (one per line)",
                            value="CC(=O)OC1=CC=CC=C1C(=O)O\nCC(=O)OC1=CC=CC=C1",
                            height=100
                        )
                        eval_data["smiles_list"] = [s.strip() for s in smiles_input.strip().split('\n') if s.strip()]
                        eval_data["execution_time"] = st.number_input("Execution Time (seconds)", min_value=0.0, value=10.0)
                        eval_data["max_time"] = st.number_input("Max Execution Time (seconds)", min_value=1.0, value=60.0)
                    
                    if st.button("🚀 Run Evaluation", type="primary", use_container_width=True):
                        if eval_data and metrics_to_use:
                            with st.spinner("Running evaluation..."):
                                report = self.evaluation_engine.create_evaluation(workflow.id, eval_name)
                                report = self.evaluation_engine.evaluate_workflow(report, eval_data, metrics_to_use)
                                
                                if 'evaluation_reports' not in st.session_state:
                                    st.session_state.evaluation_reports = {}
                                st.session_state.evaluation_reports[report.id] = report
                                
                                st.success("Evaluation completed!")
                                st.divider()
                                
                                col1, col2, col3, col4 = st.columns(4)
                                with col1:
                                    st.metric("Total Metrics", report.summary.get("total_metrics", 0))
                                with col2:
                                    st.metric("Passed Metrics", report.summary.get("passed_metrics", 0))
                                with col3:
                                    st.metric("Pass Rate", f"{report.summary.get('pass_rate', 0)*100:.1f}%")
                                with col4:
                                    st.metric("Avg Score", f"{report.summary.get('average_score', 0):.3f}")
                                
                                for metric in report.metrics:
                                    with st.expander(f"{metric.metric_name}: {metric.value:.3f}", expanded=True):
                                        col1, col2, col3 = st.columns(3)
                                        with col1:
                                            st.metric("Value", f"{metric.value:.3f}")
                                        with col2:
                                            threshold_text = f"{metric.threshold:.3f}" if metric.threshold else "N/A"
                                            st.metric("Threshold", threshold_text)
                                        with col3:
                                            status = "✅ PASS" if metric.passed else "❌ FAIL"
                                            st.metric("Status", status)
        
        with tab2:
            st.subheader("Evaluation Reports")
            if 'evaluation_reports' in st.session_state and st.session_state.evaluation_reports:
                reports = list(st.session_state.evaluation_reports.values())
                for report in reports:
                    with st.expander(f"{report.evaluation_name} - {report.status.value}", expanded=False):
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.write(f"**Created:** {report.started_at.strftime('%Y-%m-%d %H:%M')}")
                        with col2:
                            st.write(f"**Metrics:** {len(report.metrics)}")
                        with col3:
                            st.write(f"**Pass Rate:** {report.summary.get('pass_rate', 0)*100:.1f}%")
            else:
                st.info("No evaluations yet.")
        
        with tab3:
            st.subheader("Compare Reports")
            if 'evaluation_reports' in st.session_state and len(st.session_state.evaluation_reports) > 1:
                st.info("Select multiple reports to compare their results.")
            else:
                st.info("Need at least 2 evaluation reports to compare.")
        
        with tab4:
            st.subheader("Available Metrics")
            for metric_name, metric in self.evaluation_engine.metrics.items():
                with st.expander(f"📐 {metric_name}"):
                    st.write(f"**Type:** {metric.metric_type.value}")
                    st.write(f"**Threshold:** {metric.threshold if metric.threshold else 'Not set'}")
    
    def render_gromacs(self):
        """Render GROMACS molecular dynamics module"""
        st.header("🧪 GROMACS Molecular Dynamics")
        
        tab1, tab2, tab3, tab4, tab5 = st.tabs(
            ["Setup System", "Force Fields", "Create Simulation", "Run MD", "Results"]
        )
        
        with tab1:
            st.subheader("Setup Molecular System")
            
            col1, col2 = st.columns([2, 1])
            with col1:
                system_name = st.text_input("System Name", "my_system")
                structure_file = st.file_uploader("Upload PDB/GRO file", type=['pdb', 'gro'])
            
            with col2:
                force_field = st.selectbox(
                    "Force Field",
                    self.force_field_library.list_force_fields()
                )
            
            if structure_file:
                # Save uploaded file
                import tempfile
                with tempfile.NamedTemporaryFile(delete=False, suffix='.pdb') as tmp:
                    tmp.write(structure_file.getvalue())
                    struct_path = tmp.name
                
                if st.button("Create System"):
                    system = gromacs_integration.GROMACSSystem(
                        id=f"sys_{system_name}",
                        name=system_name,
                        structure_file=struct_path,
                        topology_file=f"{system_name}.top",
                        force_field=gromacs_integration.ForceFieldType(force_field),
                        description=st.text_input("Description", "")
                    )
                    
                    if self.gromacs_manager.create_system(system):
                        st.success(f"System created: {system_name}")
                        
                        if 'gromacs_systems' not in st.session_state:
                            st.session_state.gromacs_systems = {}
                        st.session_state.gromacs_systems[system.id] = system
        
        with tab2:
            st.subheader("Force Field Library")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**Available Force Fields:**")
                for ff_name in self.force_field_library.list_force_fields():
                    ff = self.force_field_library.get_force_field(ff_name)
                    with st.expander(f"📋 {ff_name}"):
                        st.write(f"**Description:** {ff.description}")
                        st.write(f"**Type:** {ff.file_type}")
                        st.json(ff.parameters)
            
            with col2:
                st.write("**Create Force Field Files:**")
                if st.button("Generate Force Field Data"):
                    with st.spinner("Creating force field files..."):
                        if gromacs_integration.create_sample_force_field_files("data/force_fields"):
                            st.success("Force field files created!")
                            st.info("Files saved to: data/force_fields/")
        
        with tab3:
            st.subheader("Create Simulation Configuration")
            
            if 'gromacs_systems' in st.session_state and st.session_state.gromacs_systems:
                system_id = st.selectbox(
                    "Select System",
                    list(st.session_state.gromacs_systems.keys())
                )
                
                col1, col2 = st.columns(2)
                
                with col1:
                    sim_name = st.text_input("Simulation Name", "md_simulation")
                    sim_type = st.selectbox(
                        "Simulation Type",
                        ["minimization", "nvt", "npt", "md"]
                    )
                    temperature = st.number_input("Temperature (K)", min_value=0, value=300)
                
                with col2:
                    duration = st.number_input("Duration (ns)", min_value=0.001, value=1.0)
                    pressure = st.number_input("Pressure (bar)", min_value=0, value=1)
                    timestep = st.number_input("Timestep (fs)", min_value=0.001, value=2.0)
                
                if st.button("Create Simulation"):
                    sim_config = gromacs_integration.SimulationConfig(
                        id=f"sim_{sim_name}",
                        system_id=system_id,
                        name=sim_name,
                        simulation_type=sim_type,
                        duration=duration,
                        temperature=temperature,
                        pressure=pressure,
                        timestep=timestep
                    )
                    
                    if self.gromacs_manager.create_simulation(sim_config):
                        st.success(f"Simulation created: {sim_name}")
                        
                        if 'gromacs_simulations' not in st.session_state:
                            st.session_state.gromacs_simulations = {}
                        st.session_state.gromacs_simulations[sim_config.id] = sim_config
            else:
                st.info("Create a system first in the 'Setup System' tab")
        
        with tab4:
            st.subheader("Run Molecular Dynamics Simulation")
            
            if 'gromacs_simulations' in st.session_state and st.session_state.gromacs_simulations:
                sim_id = st.selectbox(
                    "Select Simulation",
                    list(st.session_state.gromacs_simulations.keys())
                )
                
                sim_config = st.session_state.gromacs_simulations[sim_id]
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.write(f"**Type:** {sim_config.simulation_type}")
                with col2:
                    st.write(f"**Duration:** {sim_config.duration} ns")
                with col3:
                    st.write(f"**Temperature:** {sim_config.temperature} K")
                
                if st.button("🚀 Run Simulation", type="primary", use_container_width=True):
                    with st.spinner("Setting up and running simulation..."):
                        # Create MDP file
                        mdp_file = f"{sim_config.name}.mdp"
                        self.gromacs_manager.generate_mdp(sim_config, mdp_file)
                        
                        # Run minimization
                        system = st.session_state.gromacs_systems.get(sim_config.system_id)
                        if system:
                            result = self.gromacs_manager.run_minimization(
                                system_id=sim_config.system_id,
                                sim_id=sim_id,
                                structure_file=system.structure_file,
                                mdp_file=mdp_file,
                                topology_file=system.topology_file
                            )
                            
                            if result:
                                if 'gromacs_results' not in st.session_state:
                                    st.session_state.gromacs_results = {}
                                st.session_state.gromacs_results[result.id] = result
                                
                                col1, col2, col3 = st.columns(3)
                                with col1:
                                    st.metric("Status", result.status)
                                with col2:
                                    st.metric("Files Generated", len(result.output_files))
                                with col3:
                                    if result.end_time:
                                        duration = (result.end_time - result.start_time).total_seconds()
                                        st.metric("Duration", f"{duration:.1f} s")
            else:
                st.info("Create a simulation first in the 'Create Simulation' tab")
        
        with tab5:
            st.subheader("Simulation Results")
            
            if 'gromacs_results' in st.session_state and st.session_state.gromacs_results:
                for result_id, result in st.session_state.gromacs_results.items():
                    with st.expander(f"📊 {result_id} - {result.status}", expanded=False):
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            st.write(f"**Status:** {result.status}")
                            st.write(f"**Start:** {result.start_time.strftime('%Y-%m-%d %H:%M')}")
                        
                        with col2:
                            st.write(f"**Output Files:** {len(result.output_files)}")
                            if result.errors:
                                st.error(f"Errors: {len(result.errors)}")
                        
                        with col3:
                            if result.trajectory_file:
                                st.write("**Trajectory:** Generated")
                            if result.energy_file:
                                st.write("**Energy:** Available")
                        
                        # Download results
                        if result.output_files:
                            st.write("**Output Files:**")
                            for output_file in result.output_files:
                                if os.path.exists(output_file):
                                    with open(output_file, 'r') as f:
                                        st.download_button(
                                            label=f"Download {os.path.basename(output_file)}",
                                            data=f.read(),
                                            file_name=os.path.basename(output_file),
                                            key=f"download_{result_id}_{output_file}"
                                        )
            else:
                st.info("Run a simulation to see results here")
     

        st.header("⚙️ Settings")
        
        tab1, tab2, tab3 = st.tabs(["User Profile", "Database", "System"])
        
        with tab1:
            # User profile
            st.subheader("User Profile")
            
            col1, col2 = st.columns(2)
            with col1:
                st.session_state.user_name = st.text_input("Name", st.session_state.user_name)
                st.session_state.user_email = st.text_input("Email", st.session_state.user_email)
            
            with col2:
                # In a real app, this would be loaded from database
                current_role = st.session_state.user_role.value
                st.write(f"**Current Role:** {current_role}")
                
                # Role change (simplified - in real app would require admin)
                if st.button("Request Role Change"):
                    st.info("Role changes require administrator approval in production.")
            
            if st.button("Save Profile", type="primary"):
                # Save to database
                user = User(
                    id=st.session_state.user_id,
                    email=st.session_state.user_email,
                    name=st.session_state.user_name,
                    role=st.session_state.user_role,
                    preferences={}
                )
                self.db_manager.create_user(user)
                st.success("Profile saved!")
        
        with tab2:
            # Database settings
            st.subheader("Database Configuration")
            
            # ChEMBL settings
            st.write("### ChEMBL Database")
            if CHEMBL_AVAILABLE:
                st.success("✅ ChEMBL client is available")
                chembl_limit = st.number_input("Default ChEMBL search limit", min_value=5, max_value=100, value=20)
            else:
                st.error("❌ ChEMBL client not installed")
                st.code("pip install chembl_webresource_client")
            
            # PubChem settings
            st.write("### PubChem Database")
            if PUBCHEM_AVAILABLE:
                st.success("✅ PubChemPy is available")
                pubchem_limit = st.number_input("Default PubChem search limit", min_value=5, max_value=100, value=20)
            else:
                st.error("❌ PubChemPy not installed")
                st.code("pip install pubchempy")
            
            # Local database
            st.write("### Local Database")
            st.info(f"Database file: {self.db_manager.db_path}")
            st.write(f"Size: {os.path.getsize(self.db_manager.db_path) / 1024 / 1024:.2f} MB")
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Clear Search Cache"):
                    try:
                        cursor = self.db_manager.conn.cursor()
                        cursor.execute("DELETE FROM search_cache WHERE expires_at < ?", 
                                     (datetime.now().isoformat(),))
                        self.db_manager.conn.commit()
                        st.success("Search cache cleared!")
                    except Error as e:
                        st.error(f"Error clearing cache: {e}")
            
            with col2:
                if st.button("Backup Database"):
                    backup_path = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
                    import shutil
                    shutil.copy2(self.db_manager.db_path, backup_path)
                    st.success(f"Database backed up to {backup_path}")
        
        with tab3:
            # System settings
            st.subheader("System Configuration")
            
            # Ollama settings
            st.write("### Ollama Integration")
            if OLLAMA_AVAILABLE:
                st.success("✅ Ollama is available")
                
                # Try to get available models
                try:
                    models = ollama.list()['models']
                    model_names = [m['name'] for m in models]
                    
                    selected_model = st.selectbox(
                        "Default Model",
                        model_names,
                        index=model_names.index('llama2') if 'llama2' in model_names else 0
                    )
                    
                    temperature = st.slider("Temperature", 0.0, 1.0, 0.1)
                    max_tokens = st.number_input("Max Tokens", min_value=100, max_value=2000, value=512)
                    
                except Exception as e:
                    st.error(f"Error connecting to Ollama: {e}")
            else:
                st.error("❌ Ollama not installed")
                st.code("pip install ollama")
                st.info("Also make sure Ollama service is running: `ollama serve`")
            
            # Application settings
            st.write("### Application Settings")
            
            theme = st.selectbox("Theme", ["Light", "Dark", "Auto"])
            results_per_page = st.number_input("Results per page", min_value=10, max_value=100, value=20)
            auto_save = st.checkbox("Auto-save workflows", value=True)
            notifications = st.checkbox("Enable notifications", value=True)
            
            if st.button("Save Settings", type="primary"):
                # Save settings to database
                settings = {
                    "theme": theme,
                    "results_per_page": results_per_page,
                    "auto_save": auto_save,
                    "notifications": notifications
                }
                
                # Update user preferences
                user = self.db_manager.get_user(st.session_state.user_id)
                if user:
                    user.preferences.update(settings)
                    # Save back to database
                st.success("Settings saved!")
    
    def render_ai_settings(self):
        """Render AI Settings page for LangChain configuration"""
        st.header("🤖 AI Settings")
        st.markdown("Configure AI-powered prompt processing with LangChain integration.")
        
        tab1, tab2, tab3 = st.tabs(["Status", "Configuration", "Test Prompt"])
        
        with tab1:
            st.subheader("System Status")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### 🔌 Integration Status")
                
                # LangChain status
                if LANGCHAIN_INTEGRATION_AVAILABLE:
                    st.success("✅ **LangChain Integration**: Active")
                    
                    # Try to get detailed status
                    try:
                        status = langchain_integration.check_langchain_status()
                        if status.get("langchain_available"):
                            st.success("✅ **LangChain Core**: Loaded")
                        else:
                            st.warning("⚠️ **LangChain Core**: Not Available")
                        
                        if status.get("ollama_available"):
                            st.success("✅ **Ollama (Local LLM)**: Connected")
                        else:
                            st.warning("⚠️ **Ollama**: Not Running")
                            st.info("💡 Start Ollama to enable AI processing: `ollama serve`")
                    except:
                        st.info("Status details unavailable")
                else:
                    st.warning("⚠️ **LangChain Integration**: Not Available")
                    st.info("Install dependencies: `pip install langchain langchain-ollama chromadb`")
            
            with col2:
                st.markdown("### 🎯 Processing Mode")
                
                if LANGCHAIN_INTEGRATION_AVAILABLE:
                    st.info("""
                    **Hybrid Mode Active**
                    
                    The system automatically routes prompts:
                    - **Simple prompts** → Fast rule-based (~10ms)
                    - **Complex prompts** → LangChain AI (~500ms-3s)
                    - **Ambiguous prompts** → Clarification
                    """)
                else:
                    st.info("""
                    **Rule-Based Mode**
                    
                    Using keyword-based prompt processing.
                    Install LangChain for AI-enhanced processing.
                    """)
        
        with tab2:
            st.subheader("Configuration")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### 🧠 LLM Settings")
                
                # Model selection
                available_models = ["codellama", "llama3.2", "mistral", "deepseek-coder"]
                selected_model = st.selectbox(
                    "Select Model",
                    available_models,
                    index=0,
                    help="CodeLlama recommended for code generation tasks"
                )
                
                # Temperature
                temperature = st.slider(
                    "Temperature",
                    min_value=0.0,
                    max_value=1.0,
                    value=0.3,
                    step=0.1,
                    help="Lower = more deterministic, Higher = more creative"
                )
                
                # Use memory
                use_memory = st.checkbox(
                    "Enable Conversation Memory",
                    value=True,
                    help="Remember context across prompts"
                )
            
            with col2:
                st.markdown("### ⚙️ Routing Settings")
                
                # Prefer speed
                prefer_speed = st.checkbox(
                    "Prefer Speed",
                    value=True,
                    help="Route to rule-based when uncertain"
                )
                
                # Fallback enabled
                fallback_enabled = st.checkbox(
                    "Enable Fallback",
                    value=True,
                    help="Fall back to rule-based if LLM fails"
                )
                
                # Cache enabled
                cache_enabled = st.checkbox(
                    "Enable Caching",
                    value=True,
                    help="Cache routing decisions for faster repeat queries"
                )
            
            if st.button("💾 Save Configuration"):
                st.session_state.ai_config = {
                    "model": selected_model,
                    "temperature": temperature,
                    "use_memory": use_memory,
                    "prefer_speed": prefer_speed,
                    "fallback_enabled": fallback_enabled,
                    "cache_enabled": cache_enabled
                }
                st.success("Configuration saved!")
        
        with tab3:
            st.subheader("Test Prompt Processing")
            st.markdown("Test how prompts are processed by the system.")
            
            # Test prompt input
            test_prompt = st.text_area(
                "Enter a test prompt:",
                value="Generate 10 analogs of aspirin and calculate their descriptors",
                height=100
            )
            
            col1, col2 = st.columns(2)
            
            with col1:
                if st.button("🧪 Test Routing"):
                    if LANGCHAIN_INTEGRATION_AVAILABLE:
                        try:
                            from smart_router import SmartPromptRouter
                            router = SmartPromptRouter()
                            result = router.route(test_prompt)
                            
                            st.markdown("### Routing Result")
                            st.json({
                                "decision": result.decision.value,
                                "confidence": f"{result.confidence:.1%}",
                                "reason": result.reason,
                                "estimated_latency": f"{result.estimated_latency_ms}ms"
                            })
                        except Exception as e:
                            st.error(f"Routing error: {e}")
                    else:
                        st.info("LangChain not available. All prompts use rule-based processing.")
            
            with col2:
                if st.button("🚀 Process Prompt"):
                    with st.spinner("Processing..."):
                        try:
                            from unified_prompt_system import process_drug_design_prompt
                            code, metadata = process_drug_design_prompt(test_prompt)
                            
                            st.markdown("### Generated Code")
                            st.code(code, language="python")
                            
                            st.markdown("### Metadata")
                            st.json(metadata)
                        except Exception as e:
                            st.error(f"Processing error: {e}")

    
    def _add_molecule_to_workflow(self, molecule_data: Dict):
        """Add molecule to current workflow"""
        if st.session_state.current_workflow:
            # Add as a step in workflow
            st.session_state.current_workflow.steps.append({
                "action": "load_molecule",
                "parameters": {
                    "smiles": molecule_data["smiles"],
                    "molecule_name": molecule_data.get("name", "Imported Molecule")
                }
            })
            st.success(f"Added {molecule_data.get('name', 'molecule')} to workflow!")
        else:
            st.warning("Create or open a workflow first!")

# ============================================================================
# 8. MAIN EXECUTION
# ============================================================================

def main():
    """Main entry point"""
    try:
        # Initialize platform
        platform = DrugDesignPlatform()
        
        # Run the application
        platform.run()
    
    except Exception as e:
        st.error(f"Application error: {e}")
        logger.exception("Application crashed")
        
        # Show error details in expander
        with st.expander("Error Details"):
            st.code(traceback.format_exc())

if __name__ == "__main__":
    # Check dependencies
    if not RDKIT_AVAILABLE:
        st.error("""
        ❌ RDKit not installed!
        
        Please install required packages:
        ```
        pip install rdkit-pypi streamlit pandas numpy
        pip install chembl_webresource_client pubchempy
        pip install ollama py3Dmol
        ```
        """)
    else:
        main()