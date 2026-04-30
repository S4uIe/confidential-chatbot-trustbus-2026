# ====== Model download ======

if ! [ -d "./models" ]
then
	mkdir ./models
fi

cd ./models

echo "Do you want to download \"Mistral-7B-Instruct-v0.2\" model from mistralai? [Y/N]"
read rep
if [ "$rep" == "Y" ] || [ "$rep" == "y" ];
then
	if ! [ -x "$( command -v git-lfs)" ]
	then
		echo '[ERROR] git-lfs is not installed.' >&2
		exit 1
	fi
	git lfs install
	git clone https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.2
else
	echo "[INFO] skiping model download"
fi
