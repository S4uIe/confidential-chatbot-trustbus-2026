# Benchmark on confidential chatbot

## Overview

This project benchmarks a chatbot using a local LLM with vllm and an open-webui interface.



## Installation

### Download the model

Run:
```bash
./install_models.sh
```
This will download Mistral-7B-Instruct-v0.2.

### Install Python via pyenv (required for open-webui)

Install pyenv:
```bash
curl https://pyenv.run | bash
```
To use the current version of open-webui you should install `pyenv`:
``

Add the following to your shell config (`~/.bashrc`, `~/.zshrc`, or `~/.profile`):
```bash
export PYENV_ROOT="$HOME/.pyenv"
export PATH="$PYENV_ROOT/bin:$PATH"

eval "$(pyenv init --path)"
eval "$(pyenv init -)"
```

Then install and set Python 3.11.10:
```bash
pyenv install 3.11.10
pyenv local 3.11.10
```

### Install project dependencies
```bash
./install.sh
```

## Running the Benchmark

Run:
```bash
./run.sh <model_path> <app.py> <dataset> <num_parallel_users>
```

Example:
```bash
./run.sh ./models/Mistral-7B-Instruct-v0.2/ app.py ./datasets/all_7408_bound-1-11_bound_max-700.json 10
```
This will:
- Load the model using vllm
- Start the open-webui server
- Run the benchmark dataset
- Simulate 10 parallel users

You should use Slurm or redirect output to a file for long runs.

## Benchmark Results

After execution, concatenate all log files and run:
```bash
python3 parse_log.py <log_file> [output_name]
```
This generates a JSON file containing all benchmark results.