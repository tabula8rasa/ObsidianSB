![[Pasted image 20261215150018.png|800]]
# What Are Keys and Why They Matter?

- **Definition**: Keys are attributes or sets of attributes used to uniquely identify a row (or tuple) within a table (or relation).
- **Purpose**: They establish connections between tables and assist in finding distinct records.
- **Challenge**: In the tangible realm, vast quantities of data are accessible, and DBMS utilizes numerous tables to house this data. These tables often contain many duplicate or unsorted records, making retrieval without constraints a formidable challenge.
- **Resolution**: The implementation of keys effectively resolves this predicament by guaranteeing uniqueness and separation of records.

# Super Key

*Any Combination That Guarantees Uniqueness, Even with Redundancy*

- **Definition**: A super key is a collection of one or more columns that can identify every row uniquely in a table.
- **Key Property**: It may include extra attributes not strictly needed for uniqueness (i.e., it does not have to be minimal).
- **Conceptual Role**: Super keys form the base from which candidate keys are derived once unnecessary attributes are removed.
- **Example**: In a Students table, if StudentID is unique, then (StudentID), (StudentID, Email), or (StudentID, Name, ContactNumber) are all super keys.

# Candidate Key

*The Shortest Possible Key That Qualifies to Become Primary*

- **Definition**: A candidate key is a minimal set of attributes that can uniquely identify a row in a table. It is a minimal superkey; removing any column would break uniqueness.
- **Properties**: It must have distinct/unique values, must contain only the minimal necessary attributes, and typically must not include null values.
- **Multiplicity**: A table can have multiple candidate keys.
- **Example**: In a Students table, candidates could be {StudID}, {Roll No}, or {Email}.

# Primary Key

*Unique, Non-Null, and the Foundation of All Table Relationships*

- **Selection**: The Primary Key (PK) is the Candidate Key chosen by the database administrator to uniquely identify tuples in a table.
- **Rule 1: Uniqueness**: It must contain unique values across all rows.
- **Rule 2: Non-Null**: The PK field cannot be left NULL; it must always contain a value.
- **Quantity**: A table can have only one Primary Key.
- **Importance**: It guarantees unique identification, supports data integrity by prohibiting redundant records, enhances the speed of data retrieval (often indexed), and is crucial for building associations between tables.

# Unique Key vs. Primary Key

*The Primary Key's Strict Brother: Unique Keys Allow Flexibility*

- **Unique Key (UK) Definition**: Ensures that no two rows share the same value for a specified column.
- **PK vs. UK Difference**:
- **Nulls**: PK never permits null values. UK typically allows one null entry, depending on the database system.
- **Quantity**: Only one PK per table. Multiple UKs can exist per table.
- **Role**: PK is the main reference for relationships (Foreign Keys refer to it). UK provides an extra layer of uniqueness.
- **Usage**: Unique keys are commonly used for non-primary identification fields like Email or Username where a null value might be temporarily permissible, but duplicates are not.

# Alternate and Secondary Keys

*Unique Identifiers Waiting in the Wings*

- **Alternate Key Definition**: Any Candidate Key that was not selected as the Primary Key.
- **Function**: They still uniquely identify rows and uphold uniqueness constraints. They offer backup uniqueness if the PK ever needs revision.
- **Secondary Key Connection**: Alternate keys are sometimes referred to as secondary keys.
- **Separate Secondary Key Concept**: Note that some sources define a "Secondary Key" separately as an attribute used merely for searching and indexing, not necessarily for unique identification, purely to enhance query performance.

# Foreign Key

*Enforcing Referential Integrity Across Tables*

- **Definition**: A Foreign Key (FK) is a column (or set of columns) in one table (the child/referencing table) that points to the Primary Key (or Unique Key) in another table (the parent/referenced table).
- **Purpose**: To establish a relationship between two tables and maintain referential integrity.
- **Uniqueness/Nulls**: An FK does not need to be unique and often contains duplicate values (supporting one-to-many relationships). It can be NULL if the relationship is optional.
- **Real-World Example**: A CustomerID in an Orders table referencing the CustomerID Primary Key in the Customers table.

# Composite Keys

*Achieving Uniqueness When No Single Field Suffices*

- **Definition**: A composite key (or compound key) is a combination of two or more columns that, together, uniquely identify each row in a table.
- **Necessity**: Used when no single column can serve as the unique identifier on its own.
- **Use Case**: Frequently used to define the primary key in many-to-many junction tables.
- **Example**: In a StudentCourse table, neither StudentID nor CourseID is unique alone, but the combination (StudentID, CourseID) is unique, acting as the composite key.

# Surrogate and Natural Keys

*System-Generated Integers vs. Real-World Natural Keys*

- **Surrogate Key Definition**: A system-generated column that identifies each row but has no direct connection to real-world business data.
- **Characteristics**: Often an auto-incrementing integer (like UserID), or sometimes a UUID. It is stable and non-changing.
- **Natural Key Definition**: The opposite of a surrogate key; it is composed of meaningful business data (e.g., Social Security Number, Email, or a combination like (file_location, file_name)).
- **When to use Surrogate**: Use Surrogate Keys when Natural Keys are long, changeable, or not guaranteed to be unique. They simplify relationships and data migrations because real-world data might vary.

# Comparison Matrix Cheat Sheet

*The Rules Defined: Uniqueness, Nulls, and Quantity*

| Key Type | Uniqueness Required | Null Values Allowed | Quantity Per Table | Purpose |
| --- | --- | --- | --- | --- |
| Primary Key | Required | **NOT Allowed** | One | Main unique identifier & relationship anchor |
| Unique Key | Required | Typically **One** Null | Multiple | Secondary unique constraint |
| Candidate Key | Required | Typically **NOT Allowed** | Multiple | Potential Primary Key |
| Foreign Key | Not Required | Allowed (If Optional) | Multiple | Referential integrity & linking tables |
| Super Key | Required | Allowed | Many | Broader unique identifier (non-minimal) |

# Performance and Indexing

*Keys as Access Points: Why Indexing Foreign Keys is Non-Negotiable*

- **Query Speed**: Keys function as indexed access points, significantly speeding up queries and reducing resource use.
- **Indexing PKs**: Primary Keys are automatically indexed by most DBMS systems for fast lookups.
- **Indexing FKs**: Foreign keys should always be indexed. The absence of proper indexing on foreign keys causes JOIN-heavy queries to degrade exponentially as data volumes grow, leading to multi-minute bottlenecks.
- **Benefit**: Well-chosen keys speed up lookups because the database quickly locates exact matches without sifting through unnecessary information.

# ULIDs and Snowflake IDs

*Overcoming Bottlenecks in Distributed Systems (No More Auto-Increments!)*

- **Query Speed**: Keys function as indexed access points, significantly speeding up queries and reducing resource use.
- **Indexing PKs**: Primary Keys are automatically indexed by most DBMS systems for fast lookups.
- **Indexing FKs**: Foreign keys should always be indexed. The absence of proper indexing on foreign keys causes JOIN-heavy queries to degrade exponentially as data volumes grow, leading to multi-minute bottlenecks.
- **Benefit**: Well-chosen keys speed up lookups because the database quickly locates exact matches without sifting through unnecessary information.

# Temporal Keys

*Tracking Data Validity and Transaction Time for Compliance*

- **Temporal Database Shift**: Traditional databases only store the current state; temporal databases maintain historical states through explicit timestamping.
- **Time Dimensions: Distinguishes between**:
  - **Valid Time**: When the fact was true in reality.
  - **Transaction Time**: When the fact was recorded in the database.
- **Temporal PKs (SQL:2011)**: Enforce entity integrity across time periods using PRIMARY KEY (...) WITHOUT OVERLAPS.
- **Example (PostgreSQL 18)**: Bitemporal support tracks both system time and valid time simultaneously, crucial for complex historical queries like financial audits ("What did we believe the account balance was on June 1st, as recorded on June 5th?").

# Keys, Security, and Compliance (GDPR, HIPAA)

*Audit Trails and Data Lineage*

- **Audit Trails**: Keys provide the foundation for data lineage tracking. Financial systems use compound keys to track transaction histories across time.
- **Compliance Mandates**: Reliable key structures are essential for compliance with regulations like GDPR, HIPAA, PCI-DSS, and SOX.
- **Data Integrity**: Foreign keys are vital for compliance, ensuring referential integrity prevents orphaned data that could compromise continuity of care records in healthcare.
- **Key Management**: Modern security mandates require cryptographically strong key generation, automated rotation, and integration with cloud provider services (AWS KMS, Azure Key Vault).
