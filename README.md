# Ride-Hailing Discrete-Event Simulation

A discrete-event simulation of a ride-hailing system (drivers and riders on a 2D map). The project is organised into packages for simulation logic, metrics (KPIs), and plotting.

## Quick Start

Go to the [main.ipynb](main.ipynb) notebook for a quick start.

Brief set up instructions are supplied in the notebook.

## Repository structure

- **Simulation/** — Core discrete-event engine: entities (Driver, Rider), system state, event calendar, and main simulation loop. See [Simulation/README.md](Simulation/README.md).
- **Metrics/** — Key performance indicators (driver and rider KPIs) computed from simulation history and final state. See [Metrics/README.md](Metrics/README.md).
- **Plotting/** — Visualisation of simulation outputs (time series and distribution histograms). See [Plotting/README.md](Plotting/README.md).
- **utility/** — Shared helpers: geometry (distances, random points), driver–rider matching, fare and cost calculations.
- **assumptions/** — Distribution and assumption modules used for parameterisation.
- **docs/** — Project documentation (package structure, roles, setup, etc.).

## Setup

### 1. Create a virtual environment (one-time)

From the project root:

```bash
# Windows (Command Prompt)
python -m venv venv

# Mac or Linux
python3 -m venv venv
```

### 2. Activate the virtual environment

```bash
# Windows (Command Prompt)
venv\Scripts\activate

# Mac or Linux
source venv/bin/activate
```

Your prompt will show `(venv)` when the environment is active.

### 3. Install dependencies

With the environment activated:

```bash
pip install -r requirements.txt
# or: pip3 install -r requirements.txt
```

Check your Python version with `python --version` or `python3 --version` if needed.

## Running the simulation

From the project root (with dependencies installed), open and run the main notebook:

```bash
jupyter notebook main.ipynb
```

`main.ipynb` runs the simulation with default and observed parameter sets (optionally with multiple seeds) and can compare KPIs across parameter variants. The notebook imports `run_with_multiple_seeds` and `alter_with_observed_dists` from **KPI_Study** for multi-seed runs and assumption–observation comparison.

## Dependencies

Python 3 with NumPy, SciPy, pandas, and matplotlib. See [docs/InstallVirtualEnv.md](docs/InstallVirtualEnv.md) for environment setup.

## Documentation

- Package-level details: [Simulation/README.md](Simulation/README.md), [Metrics/README.md](Metrics/README.md), [Plotting/README.md](Plotting/README.md).
- Package layout and imports: [docs/PythonPackageStructure.md](docs/PythonPackageStructure.md).
- Entity and event overview: [docs/objects.md](docs/objects.md).
