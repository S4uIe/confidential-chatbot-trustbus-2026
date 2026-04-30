#!/bin/bash

if ! [ -x "$(command -v python3)" ]
then
	echo '[ERROR] python3 is not installed.' >&2
	exit 1
fi

python3 -m venv venv
	source ./venv/bin/activate
	if [ $? != 0 ]
	then
		echo '[ERROR] failed to activate venv.' >&2
		exit
	fi
pip install --upgrade pip
pip install requests

# ====== Open-WebUI setup ======
echo "Do you want to build Open-WebUI from source? [Y/N]"
read rep
if [ "$rep" == "Y" ] || [ "$rep" == "y" ];
then
	# ====== Open-WebUI From SRCS ======
	# get open-webui repo
	git clone https://github.com/open-webui/open-webui.git
	cp "./res/open-webui/openwebui_export.env" "./open-webui/.env"
	cd open-webui
	git checkout 8dae237a0bfdac4b7f55b463b3e2769ea4b94a0b

	cd backend
	python3 -m venv venv
	source ./venv/bin/activate
	if [ $? != 0 ]
	then
		echo '[ERROR] failed to activate venv.' >&2
		exit
	fi

	pip install --upgrade pip
	pip install --no-cache-dir -r requirements.txt
	if [ $? != 0 ]
	then
		echo '[ERROR] failed to install requirements for Open-WebUI' >&2
		exit
	fi
	cp ./../../res/open-webui/open-webui_bench_openai.py ./open_webui/routers/openai.py
	cd ./../../.

elif [ "$rep" == "N" ] || [ "$rep" == "n" ];
then
	echo "Do you want to download Open-WebUI via pip? [Y/N]"
	read rep
	if [ "$rep" == "Y" ] || [ "$rep" == "y" ];
	then
		# ====== Open-WebUI From PIP ======
		python3 -m venv venv
		source ./venv/bin/activate
		if [ $? != 0 ]
		then
			echo '[ERROR] failed to activate venv.' >&2
			exit
		fi
		pip install --upgrade pip
		pip install open-webui
		if [ $? != 0 ]
		then
			echo '[ERROR] failed to install requirements for Open-WebUI' >&2
			exit
		fi
	elif [ "$rep" != "N" ] && [ "$rep" != "n" ];
	then
		echo "[ERROR] invalid choice"
		exit 1
	fi
else
	echo "[ERROR] invalid choice"
	exit 1
fi

# ====== vllm setup ======
echo "Do you want to build vLLM from source? [Y/N]"
read rep
if [ "$rep" == "Y" ] || [ "$rep" == "y" ];
then
	# ====== vllm From SRCS ======
	git clone https://github.com/vllm-project/vllm.git
	cd ./vllm
	git checkout 4b7869d6bc64f5b124e2403891b4c2e29713bbf5
	python3 -m venv venv
	source ./venv/bin/activate
	if [ $? != 0 ]
	then
		echo '[ERROR] failed to activate venv.' >&2
		exit
	fi
	pip install --upgrade pip
	pip install -e .
	if [ $? != 0 ]
	then
		echo '[ERROR] failed to install requirements for vllm.' >&2
		exit
	fi
	deactivate
	cp ./../res/vllm/entrypoints/openai/chat_completion/api_router.py ./vllm/entrypoints/openai/chat_completion/api_router.py
	cp ./../res/vllm/entrypoints/openai/chat_completion/serving.py ./vllm/entrypoints/openai/chat_completion/serving.py
	cd ..
elif [ "$rep" == "N" ] || [ "$rep" == "n" ];
then
	echo "Do you want to download vllm via pip? [Y/N]"
	read rep
	if [ "$rep" == "Y" ] || [ "$rep" == "y" ];
	then
		# ====== vllm From PIP ======
		python3 -m venv venv
		source ./venv/bin/activate
		if [ $? != 0 ]
		then
			echo '[ERROR] failed to activate venv.' >&2
			exit
		fi
		export PATH=$PATH:$HOME/.local/bin
		pip install --upgrade pip
		pip install --no-cache-dir vllm
		if [ $? != 0 ]
		then
			echo '[ERROR] failed to install requirements for vllm.' >&2
			exit
		fi
		deactivate
	elif [ "$rep" != "N" ] && [ "$rep" != "n" ];
	then
		echo "[ERROR] invalid choice"
		exit 1
	fi
else
	echo "[ERROR] invalid choice"
	exit 1
fi