Healthcare Data Pipeline (Python + SQL)

Designed and implemented a production-style healthcare ETL pipeline to process structured patient and encounter data using Python and SQLite.

Architecture
Raw Healthcare CSV Data
        ↓
Extract Layer
        ↓
Data Transformation
        ↓
Validation Engine
        ↓
Referential Integrity Enforcement
        ↓
Quarantine Handling
        ↓
SQL Warehouse
        ↓
Analytics Queries

Features

Extracted structured healthcare datasets generated using Synthea

Normalized patient and provider schemas

Implemented automated validation checks:

Required field validation

Domain constraints

Logical timestamp validation

Referential integrity enforcement

Implemented quarantine workflow for orphan healthcare records

Generated automated data quality scoring

Loaded validated datasets into relational SQLite warehouse

Executed SQL analytics queries for healthcare utilization insights

Technologies

Python

Pandas

SQLite

SQL

Data Validation Engineering

Scale Tested

2,000+ patient records

100,000+ healthcare encounter transactions