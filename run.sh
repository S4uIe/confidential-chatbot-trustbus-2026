#!/bin/bash
#SBATCH -c 16                               # Number of CPU cores
#SBATCH --mem=20G                           # Memory allocation
#SBATCH --time=48:00:00                     # Max runtime (48 hours)
#SBATCH -p GPU                              # Partition name (change if different on your cluster)
#SBATCH --gres=gpu:1                        # Number of GPUs
#SBATCH --job-name=vllm_serve               # Job name
#SBATCH --output=logs/app_output_%j.log     # Standard output (%j = jobid)
#SBATCH --error=logs/app_error_%j.log       # Standard error
#SBATCH --export=ALL                        # Export all environment variables


# ====== Check args ======
if [ -z "$1" ] || [ -z "$2" ] || [ -z "$3" ] || [ -z "$4" ];
then
	echo "[INFO] missing args"
	echo "Usage: $0 <model> <app.py> <data_set> <num_parallel_users>"
	exit 1
else
	if [ ! -f "$2" ] || [ ! -f "$3" ];
	then
		echo "[ERROR] cannot find one of the args"
		exit 1
	fi
fi

# ====== Logs dir ======
if ! [ -d "./logs" ]
then
	mkdir ./logs
fi

# ====== Launch Open-WebUI server ======
echo "[$(date)] Starting Open-WebUI job on node $(hostname)"

HOST_OPEN_WEBUI="127.0.0.1"
PORT_OPEN_WEBUI="8080"

echo "Launching Open-WebUI on port $PORT_OPEN_WEBUI ($HOST_OPEN_WEBUI)"

if ! [ -f "./res/open-webui/openwebui_export.env" ]
then
	echo "[WARNING] env file \"./res/open-webui/openwebui_export.env\" not found, runing open-webui with default setings"
else
	export $(cat ./res/open-webui/openwebui_export.env)
fi

if [ -d "./open-webui" ]
then
	# if you build from src (note: need to find a way to set the host/port)
	echo "starting open-webui from source..."
	cd ./open-webui/backend
	source ./venv/bin/activate
	sh dev.sh > ./../../logs/open-webui_${SLURM_JOB_ID}.log 2>&1 & 
	OPEN_WEBUI_PID=$!
	deactivate
	cd ./../../.
else
	echo "starting open-webui..."
	source ./venv/bin/activate
	open-webui serve --host ${HOST_OPEN_WEBUI} --port ${PORT_OPEN_WEBUI} 2>&1 &
	OPEN_WEBUI_PID=$!
	deactivate
fi

echo "Open-WebUI server PID: ${OPEN_WEBUI_PID}"
export OPEN_WEBUI_API_BASE="http://${HOST_OPEN_WEBUI}:${PORT_OPEN_WEBUI}"

echo "Waiting for Open-WebUI server to be ready..."
for i in {1..60}; do
	if (echo > /dev/tcp/${HOST_OPEN_WEBUI}/${PORT_OPEN_WEBUI}) >/dev/null 2>&1; then
		echo "Open-WebUI server is ready."
		break
	fi
	sleep 1
	if [ "$i" -eq 60 ]; then
		echo "[ERROR] Open-WebUI server did not become ready in time."
		echo "[INFO] logs file: ./logs/open-webui_${SLURM_JOB_ID}.log"
		echo "If it's your first time runing Open-WebUI, use the \"./run_openwebui_stda.sh\" script (this can take some time)"
		exit 1
	fi
done

# ====== Setup ======
# set -e # Exit immediately on error (never kill Open-Webui & vllm process in case of error)

# ====== Launch vLLM server ======
echo "[$(date)] Starting vLLM job on node $(hostname)"

if [ -z "$CUDA_HOME" ];
then
	export CUDA_HOME="."
fi

MODEL="$1"
HOST_VLLM="127.0.0.1"
PORT_VLLM="8000"
SERVING_MODEL=test_model

echo "Launching vLLM for model: $MODEL on port $PORT_VLLM ($HOST_VLLM)"
if [ -d "./vllm" ]
then
	# if you build from src
	echo "starting vllm from source..."
	source ./vllm/venv/bin/activate
else
	echo "starting vllm..."
	source ./venv/bin/activate
fi

vllm serve $MODEL\
	--host $HOST_VLLM --port $PORT_VLLM \
	--served-model-name $SERVING_MODEL \
	--gpu-memory-utilization 0.7 \
	--max-num-seqs 8 \
	--disable-uvicorn-access-log > ./logs/vllm_${SLURM_JOB_ID}.log 2>&1 &
VLLM_PID=$!
deactivate

echo "vLLM server PID: ${VLLM_PID}"

export SERVING_API_BASE="http://${HOST_VLLM}:${PORT_VLLM}/v1"
export SERVING_MODEL="$SERVING_MODEL"
export SERVING_API_KEY="EMPTY"

echo "Waiting for vLLM server to be ready..."
for i in {1..60}; do
	if (echo > /dev/tcp/${HOST_VLLM}/${PORT_VLLM}) >/dev/null 2>&1; then
		echo "vLLM server is ready."
		break
	fi
	sleep 1
	if [ "$i" -eq 60 ]; then
		echo "[ERROR] vLLM server did not become ready in time."
		echo "[INFO] logs file: ./logs/vllm_${SLURM_JOB_ID}.log"
		echo "Stopping Open-WebUI server..."
		kill "${OPEN_WEBUI_PID}" >/dev/null 2>&1 || true
		wait "${OPEN_WEBUI_PID}" >/dev/null 2>&1 || true
		exit 1
	fi
done

echo "starting python job with $2 $3 $4"
echo "Runing python job..."
source ./venv/bin/activate
start_ts=$(date +%s)
python "./$2" "$3" "$4"
end_ts=$(date +%s)
deactivate
echo "Python finished. Total runtime (seconds): $((end_ts - start_ts))"

echo "Stopping vLLM server..."
kill "${VLLM_PID}" >/dev/null 2>&1 || true
wait "${VLLM_PID}" >/dev/null 2>&1 || true

echo "Stopping Open-WebUI server..."
kill "${OPEN_WEBUI_PID}" >/dev/null 2>&1 || true
wait "${OPEN_WEBUI_PID}" >/dev/null 2>&1 || true

echo "Job ended at $(date)"
