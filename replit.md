# Overview

This is a Customer Relationship Management (CRM) system built with Python and Streamlit. The application provides comprehensive customer management capabilities including customer data management, activity tracking, reporting, and Excel data import functionality. The system is designed to help businesses manage customer relationships, track interactions, and generate insights through various reports and dashboards.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Frontend Architecture
- **Framework**: Streamlit web application framework
- **UI Components**: Multi-page application with sidebar navigation
- **Pages**: Dashboard, Customer Management, Activity Tracking, Reports, Data Import, and Settings
- **Caching**: Uses Streamlit's caching decorators for database and manager initialization
- **Layout**: Wide layout with expandable sidebar for navigation

## Backend Architecture
- **Language**: Python with object-oriented design
- **Core Components**:
  - `CustomerManager`: Handles all customer CRUD operations
  - `ActivityTracker`: Manages customer activity logging and tracking
  - `ReportsManager`: Generates charts and analytics using Plotly
  - `ExcelImporter`: Processes and imports data from Excel files
  - `Database`: SQLite database abstraction layer
- **Design Pattern**: Manager pattern with separate classes for different business domains
- **Error Handling**: Comprehensive logging and exception handling throughout

## Data Storage
- **Database**: SQLite database stored locally as `crm_database.db`
- **Tables**:
  - `customers`: Core customer information with timestamps
  - `activities`: Customer interaction tracking linked via foreign key
- **Indexing**: Performance indexes on email and status fields
- **Data Integrity**: Foreign key constraints and cascade deletes

## Data Processing
- **Excel Import**: Pandas-based Excel file processing with column mapping
- **Data Validation**: Email format validation and phone number formatting
- **Data Normalization**: String normalization utilities for consistent data storage

## Visualization and Reporting
- **Charting Library**: Plotly Express and Plotly Graph Objects
- **Chart Types**: Pie charts for status distribution, line/bar charts for growth tracking
- **Data Export**: Support for exporting reports and data

# External Dependencies

## Python Libraries
- **streamlit**: Web application framework for the frontend interface
- **pandas**: Data manipulation and analysis, particularly for Excel import functionality
- **plotly**: Interactive charting and visualization library (plotly.express and plotly.graph_objects)
- **sqlite3**: Built-in Python SQLite database interface
- **datetime**: Built-in Python date and time handling
- **logging**: Built-in Python logging framework
- **re**: Built-in Python regular expressions for data validation
- **unicodedata**: Built-in Python Unicode normalization utilities
- **os**: Built-in Python operating system interface
- **io**: Built-in Python I/O operations

## Database
- **SQLite**: Embedded relational database for local data storage
- **Schema**: Customer and activity tables with proper relationships and indexing

## File System Dependencies
- **Excel Files**: Support for importing customer data from Excel spreadsheets
- **Local Storage**: Database file and any uploaded files stored locally

Note: The system currently uses SQLite for local development but the architecture supports migration to PostgreSQL or other databases if needed for production deployment.