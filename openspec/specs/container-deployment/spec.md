# container-deployment Specification

## Purpose
Run the browser portal and the CLI from a locally built Docker image, without a local Python or Node installation, while keeping the database, statements, reports and key on the host and the same security limits as a local setup.

## Requirements

### Requirement: Local container image

The project MUST provide a Dockerfile and a compose file that build, from the repository on the user's machine, an image running the backend with the browser portal and the CLI, so that neither Python nor Node is needed on the host. The image MUST NOT contain Electron and MUST NOT be published to a registry by the project.

#### Scenario: Start the portal

- **WHEN** the user starts the compose service
- **THEN** the portal is available at `http://127.0.0.1:8000/` in a browser on the same machine

#### Scenario: Run a CLI command

- **WHEN** the user runs a CLI command through the compose service
- **THEN** it runs inside the container against the mounted database, statements and output directory

### Requirement: No personal data in the image

The build context MUST exclude `.env`, the statement, backup, database and output directories, and every CSV, database and snapshot file that must never be committed. The database, statements and reports MUST be mounted from the host at run time, and the key MUST be passed at run time.

#### Scenario: Build with local data present

- **WHEN** the image is built in a checkout that holds statements, a database and `.env`
- **THEN** none of these files are part of any image layer

#### Scenario: Exclusion lists stay aligned

- **WHEN** a never-commit pattern is listed in `.gitignore`
- **THEN** the same pattern is excluded from the build context

### Requirement: Loopback-only exposure

Inside the container the backend MUST listen on all interfaces, and the compose file MUST publish its port only on the host loopback address.

#### Scenario: Access from another machine

- **WHEN** another machine on the network connects to the host on the portal port
- **THEN** the connection is refused

### Requirement: Encrypted database compatibility

The image MUST use SQLCipher 4 so that a database created outside the container opens inside it and the other way round, and the build MUST fail if a different major version is found. A plaintext fallback MUST NOT exist.

#### Scenario: Existing database

- **WHEN** the container starts with a database created by a local installation and the same key
- **THEN** the database opens and the stored results are shown

### Requirement: Unprivileged process

The process in the container MUST NOT run as root, and files it writes to the mounted directories MUST be owned by the user who started it.

#### Scenario: Reports written on Linux

- **WHEN** a report is generated in the container on a Linux host
- **THEN** the file in the output directory belongs to the user who started the container

### Requirement: Statement import only

The container MUST support importing CSV statements and MUST run with the IB live and IB Web API integrations switched off.

#### Scenario: IB sync in the container

- **WHEN** an IB sync is requested in the container
- **THEN** it is refused without any connection attempt

### Requirement: Make targets

The project MUST provide a Makefile whose targets wrap the compose commands for building the image, starting and stopping the portal, showing its logs, importing statements, generating a year's reports, running the FIFO coverage check, finding and removing duplicate records, and opening a shell, so that no Python command has to be typed. Each target MUST also be documented as the equivalent compose command for hosts without `make`.

#### Scenario: Generate a year's reports

- **WHEN** the user runs the report target with a year
- **THEN** the Excel and PDF reports for that year are written to the output directory

#### Scenario: Host without make

- **WHEN** the host has no `make`
- **THEN** the documentation gives the compose command for every target
