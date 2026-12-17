# EPICS Standalone Installation and Git Workflow

**Repository:** `aneeshgeo/EpicsAg`  
**Remote:** `git@github.com:aneeshgeo/EpicsAg.git`  
**Primary branch:** `main`  
**Original workstation repository:** `/home/epics/EpicsAg`

## 1. Purpose and scope

This guide records the Git activities used to assemble the `EpicsAg` repository and explains how to maintain it and reproduce the development environment on another Linux computer.

The goal is a portable, version-controlled development tree containing EPICS Base, support modules, instrument projects, Phoebus source, documentation and shared scripts. A fresh computer should be able to clone the repository, install operating-system dependencies, build the components and run the software tests without relying on the original workstation's separate source directories.

This is a development environment, not a replacement for production deployment procedures. Production IOC configurations and operational settings must remain protected.

## 2. Repository layout

The repository is organised around these directories:

```text
EpicsAg/
├── Devices/
│   ├── AVL733/
│   └── SGX-BLD1/
├── Support/
│   ├── epics-base/
│   ├── asyn/
│   ├── StreamDevice/
│   ├── phoebus/
│   └── SOURCE_MANIFEST.txt
├── Documentation/
├── Scripts/
├── .github/
│   └── workflows/
├── .gitignore
└── README.md
```

- `Devices/` contains instrument-specific EPICS and application projects.
- `Support/` contains EPICS Base, support modules and Phoebus source.
- `Documentation/` contains technical notes and installation guides.
- `Scripts/` is the location for reviewed setup, build and maintenance scripts.
- `.github/workflows/` contains automated repository checks.

AVL415 Phoebus displays are preserved in `Support/phoebus`; they are not a separate `Devices/AVL415/` project in the current repository.

## 3. Source locations and standalone structure

The original workstation had source trees outside the repository:

```text
/home/epics/epics-base
/home/epics/epics-modules/asyn
/home/epics/epics-modules/StreamDevice
/home/epics/phoebus
```

The standalone repository contains corresponding source trees under:

```text
/home/epics/EpicsAg/Support/epics-base
/home/epics/EpicsAg/Support/asyn
/home/epics/EpicsAg/Support/StreamDevice
/home/epics/EpicsAg/Support/phoebus
```

The original source directories were retained during repository assembly and validation. Do not remove them until a fresh clone has been built and tested successfully on the destination computer.

The device projects use repository-relative paths for support dependencies. For example, `Devices/AVL733/configure/RELEASE` points to the support trees under `Support/`.

## 4. Source version manifest

`Support/SOURCE_MANIFEST.txt` records upstream repositories, source commit identifiers and local configuration changes. It is essential for reproducibility: a source directory alone does not explain which upstream revision or local patch set was used.

The manifest records, among other items:

- EPICS Base `R7.0.10.1-DEV`.
- The included EPICS PVA module source revisions.
- ASYN source revision and local TIRPC/RELEASE configuration.
- StreamDevice source revision and its repository-relative support configuration.
- Phoebus source revision and retained local display/settings files.

When updating a component:

1. Identify the upstream repository and exact revision.
2. Record the revision in `SOURCE_MANIFEST.txt`.
3. Document local configuration changes.
4. Build and test the component.
5. Review the Git diff before staging and committing.

## 5. Git repository setup and inspection

Run commands from any directory by specifying the repository path:

```bash
git -C /home/epics/EpicsAg status --short --branch
git -C /home/epics/EpicsAg remote -v
git -C /home/epics/EpicsAg branch --show-current
git -C /home/epics/EpicsAg log --oneline --decorate -10
```

The expected remote is:

```text
origin  git@github.com:aneeshgeo/EpicsAg.git
```

A clean, synchronised main branch normally appears as:

```text
## main...origin/main
```

If the status shows modified, untracked, ahead or behind information, inspect it before proceeding.

## 6. Importing source trees safely

When importing an existing source tree:

1. Identify the source directory and its upstream revision.
2. Copy the required source files into the matching `Support/` or `Devices/` destination.
3. Preserve required local configuration changes.
4. Exclude generated build products and unnecessary nested Git metadata.
5. Compare important configuration files between the original and repository copy.
6. Build from the repository copy before considering the import complete.

Do not use a destructive move when a copy is sufficient. Do not overwrite or delete the original production or working source tree during initial migration.

## 7. `.gitignore` and generated files

The repository `.gitignore` excludes generated or machine-specific files such as build outputs, Python bytecode/cache directories, virtual environments, logs and temporary editor files.

Examples of common patterns are:

```gitignore
O.*
bin/
lib/
target/
__pycache__/
*.pyc
venv/
*.log
*.tmp
*.swp
```

This is illustrative only; the committed repository `.gitignore` is authoritative. Do not replace it without reviewing the existing rules.

Check why a file is ignored:

```bash
git -C /home/epics/EpicsAg check-ignore -v path/to/file
```

List untracked files that are not ignored:

```bash
git -C /home/epics/EpicsAg ls-files --others --exclude-standard
```

## 8. Normal Git development cycle

### 8.1 Check repository status

```bash
git -C /home/epics/EpicsAg status --short --branch
```

### 8.2 Review unstaged changes

```bash
git -C /home/epics/EpicsAg diff
```

### 8.3 Stage only intended files

Prefer staging a specific file or directory:

```bash
git -C /home/epics/EpicsAg add Documentation/your-document.md
```

Avoid `git add .` until you have checked for generated files, logs, backups and unrelated changes.

### 8.4 Review staged changes

```bash
git -C /home/epics/EpicsAg diff --cached
git -C /home/epics/EpicsAg status
```

Check whitespace errors:

```bash
git -C /home/epics/EpicsAg diff --cached --check
```

### 8.5 Commit

```bash
git -C /home/epics/EpicsAg commit -m "Describe the change"
```

Use a short message that identifies the purpose of the change.

### 8.6 Push

```bash
git -C /home/epics/EpicsAg push origin main
```

### 8.7 Verify synchronisation

```bash
git -C /home/epics/EpicsAg status --short --branch
```

Confirm that the branch is clean and has no `[ahead N]` or `[behind N]` indicator.

## 9. Useful Git recovery and history commands

Inspect recent commits:

```bash
git -C /home/epics/EpicsAg log --oneline --decorate --graph -15
```

Inspect a particular commit:

```bash
git -C /home/epics/EpicsAg show --stat --oneline COMMIT_ID
```

Fetch remote updates without merging:

```bash
git -C /home/epics/EpicsAg fetch origin
```

Compare local main with the remote:

```bash
git -C /home/epics/EpicsAg log --oneline main..origin/main
git -C /home/epics/EpicsAg log --oneline origin/main..main
```

If unexpected changes appear, stop and inspect them. Do not use `git reset --hard`, `git clean -fd` or force-push as routine cleanup commands: they can permanently discard work.

## 10. Fresh installation on a second Linux computer

### 10.1 Confirm the operating system and architecture

The original workstation baseline was:

- Linux Mint 22.3 (Ubuntu 24.04 Noble base)
- x86_64
- GCC 13.3.0
- GNU Make 4.3
- OpenJDK 21.0.13.1
- Maven 3.8.7
- Python 3.12.3

The destination computer should be checked rather than assumed to have identical versions.

### 10.2 Install system prerequisites

The original workstation used packages including:

- `build-essential`, `gcc`, `g++`, `make`
- `git`
- `libncurses-dev`, `libreadline-dev`, `libtirpc-dev`
- `openjdk-21-jdk`
- `maven`
- `python3`, `python3-dev`, `python3-venv`

Package availability and names can vary by distribution. Confirm the destination OS and install the matching packages before building. Hardware-specific dependencies, such as CAN adapter drivers or USB development libraries, are separate from the software-only build requirements.

### 10.3 Clone the repository

Using SSH (with a GitHub SSH key configured):

```bash
cd /home/epics
git clone git@github.com:aneeshgeo/EpicsAg.git
cd EpicsAg
```

Alternatively, use the HTTPS clone URL if SSH authentication is not configured:

```bash
git clone https://github.com/aneeshgeo/EpicsAg.git
```

Verify the checkout:

```bash
git status --short --branch
git remote -v
```

### 10.4 Build EPICS components

From the repository root, the initial build sequence is:

```bash
make -C Support/epics-base
make -C Support/asyn
make -C Support/StreamDevice
make -C Devices/AVL733
```

Builds should be performed in dependency order. Review any build errors rather than proceeding to dependent components.

The repository-relative `configure/RELEASE` files are intended to resolve support dependencies within the standalone tree. Verify these paths if the checkout is placed somewhere other than the expected `/home/epics/EpicsAg` location.

### 10.5 Run SGX-BLD1 software tests

The SGX-BLD1 unit tests use Python's built-in `unittest` framework:

```bash
python3 -m unittest discover \
  -s Devices/SGX-BLD1/python/tests -v
```

Install the project's Python requirements in an isolated virtual environment when running components that need third-party packages:

```bash
python3 -m venv Devices/SGX-BLD1/python/venv
Devices/SGX-BLD1/python/venv/bin/python -m pip install --upgrade pip
Devices/SGX-BLD1/python/venv/bin/python -m pip install \
  -r Devices/SGX-BLD1/python/requirements.txt
```

The CAN hardware adapter is required for real hardware communication, but not for the basic software unit tests.

### 10.6 Build Phoebus

Phoebus requires JDK 21 or later. From the repository root:

```bash
cd Support/phoebus
mvn clean install
```

The build can take several minutes and downloads Maven dependencies. The product distribution is generated under the Phoebus product module's `target/` directory. Generated `target/` content is not intended to be committed.

Launch the built product using the generated distribution and an appropriate settings file. Do not overwrite production settings; use a separate test settings file on the destination computer.

## 11. Device validation

### AVL733

Validate in a test environment:

- EPICS Base and support modules compile.
- The AVL733 IOC links successfully.
- StreamDevice protocol files are located correctly.
- The IOC starts using a test startup configuration.
- Simulator communication works and expected PVs are available.

Do not stop or modify a production IOC to perform this validation. Use the separate test startup file and test communication ports.

### SGX-BLD1

Validate:

- Python syntax.
- JSON configuration files.
- Unit tests.
- CAN communication separately, with the correct adapter, interface and bitrate.

### Phoebus

Validate:

- Maven build completes.
- Product distribution is generated.
- Phoebus launches.
- Test displays open.
- Production settings and existing displays remain unchanged.

## 12. Automated checks

The repository includes a GitHub Actions workflow at:

```text
.github/workflows/sgx-bld1-tests.yml
```

It checks SGX-BLD1 Python syntax, JSON configuration validity and unit tests on relevant pushes and pull requests.

The GitHub CLI (`gh`) is optional. Workflow results can also be inspected through the repository's Actions page in a web browser.

## 13. Production protection and backup policy

- Keep production IOC startup files and configurations protected.
- Use separate test startup scripts, ports and simulator instances.
- Do not overwrite existing Phoebus settings.
- Do not remove original source directories until the fresh-clone build and validation succeed.
- Back up important local configuration before making changes.
- Review every staged file before committing.
- Do not commit credentials, private keys, passwords or machine-specific secrets.

## 14. Repository milestones recorded

The repository README correction was committed and pushed as:

```text
2ece71e Correct repository README structure and device list
```

After that push, the repository status was verified as:

```text
## main...origin/main
```

This records a clean and synchronised working tree at that point in the project.

## 15. Completion criteria for a reproducible installation

The standalone installation can be considered validated on a second computer when:

1. The repository clones successfully from GitHub.
2. The source manifest and project configuration are present.
3. EPICS Base builds successfully.
4. ASYN and StreamDevice build successfully.
5. AVL733 builds and passes a simulator-based test.
6. SGX-BLD1 software tests pass.
7. Phoebus builds and launches using test settings.
8. No original production configuration has been overwritten.
9. Any destination-specific changes are documented and, where appropriate, committed.

**Long-term objective:** `EpicsAg` remains the central version-controlled source for the EPICS development environment, while generated build products, local secrets and production-specific runtime settings remain outside version control unless there is a deliberate, reviewed reason to include them.
