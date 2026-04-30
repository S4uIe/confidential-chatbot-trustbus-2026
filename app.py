import os
import sys
import time
import requests
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

OPEN_WEBUI_API_BASE=os.environ['OPEN_WEBUI_API_BASE']
SERVING_API_BASE=os.environ['SERVING_API_BASE']
SERVING_MODEL=os.environ['SERVING_MODEL']

DEFAULT_MAILEXT="@api.fr"
DEFAULT_PASSWORD="password"

# ====== Auths ======

def signin(username: str):
	url = f"{OPEN_WEBUI_API_BASE}/api/v1/auths/signin"

	data = {
		"email": f"{username}{DEFAULT_MAILEXT}",
		"password": f"{DEFAULT_PASSWORD}"
	}
	reply = requests.post(url, json=data)
	return reply.json()

def signup(username: str):
	url = f"{OPEN_WEBUI_API_BASE}/api/v1/auths/signup"

	data = {
		"name": f"{username}",
		"email": f"{username}{DEFAULT_MAILEXT}",
		"password": f"{DEFAULT_PASSWORD}"
	}
	reply = requests.post(url, json=data)
	return reply.json()

def signout():
	url = f"{OPEN_WEBUI_API_BASE}/api/v1/auths/signout"
	reply = requests.get(url)
	return reply.json()


# ====== Vllm model ======

def use_vllm(token: str):
	url = f"{OPEN_WEBUI_API_BASE}/openai/config/update"

	headers = {
		'Authorization': f'Bearer {token}',
		'Content-Type': 'application/json'
	}
	data = {
		"ENABLE_OPENAI_API": True,
		"OPENAI_API_BASE_URLS": [
			SERVING_API_BASE,
		],
		"OPENAI_API_KEYS": [
			"",
		],
		"OPENAI_API_CONFIGS": {}
	}
	reply = requests.post(url, headers=headers, json=data)

	url = f"{OPEN_WEBUI_API_BASE}/openai/verify"

	headers = {
		'Authorization': f'Bearer {token}',
		'Content-Type': 'application/json'
	}
	data = {
		"url": SERVING_API_BASE,
		"key": "",
		"config": {
			"additionalProp1": {}
		}
	}
	reply = requests.post(url, headers=headers, json=data)
	return reply.json()


def get_model_list(token: str):
	url = f"{OPEN_WEBUI_API_BASE}/api/v1/models"

	headers = {
			'Authorization': f'Bearer {token}',
			'Content-Type': 'application/json'
	}
	reply = requests.get(url, headers=headers)
	return reply.json()



# ====== Chating ======

def chat_completions(prompt: str, model: str, token: str, context: list[any], session_idx: int, turn_idx: int):
	url = f"{OPEN_WEBUI_API_BASE}/openai/chat/completions"

	headers = {
		'Authorization': f'Bearer {token}',
		'Content-Type': 'application/json'
	}

	tA = time.perf_counter()
	msg = {"role": "user", "content": prompt}
	context.append(msg)
	tB = time.perf_counter()

	data = {
		"model": model,
		"session_id": "0",
		"messages": context
	}
	tC = time.perf_counter()

	reply = requests.post(url, headers=headers, json=data)
	tD = time.perf_counter()

	reply_json = reply.json()
	if len(reply_json) <= 1:
		print(f"[BENCHMARK][WARNING][Session {session_idx}][Turn {turn_idx}] LLM returned nothing")
		assistant_reply = ""
	else:
		assistant_reply = reply_json['choices'][0]['message']['content'].strip()

	context.append({'role': "assistant", "content": assistant_reply})
	tE = time.perf_counter()

	print(
		f"[BENCHMARK][INFO][Session {session_idx}][Turn {turn_idx}] "
		f"put1={tB-tA} get={tC-tB} rest={tD-tC} put2={tE-tD} total={tE-tA}", flush=True
	)

	return assistant_reply

def run_session(session_idx: int, block: dict):
	print(f"[BENCHMARK][INFO][Session {session_idx}] started for {len(block['messages'])} turns")

	username = f"user_{session_idx}"

	# signin/signup
	user = signin(username)
	if len(user) <= 1:
		user = signup(username)

	if len(user) <= 1:
		print(f"[BENCHMARK][ERROR][Session {session_idx}] fail to signin/signup")
		return

	token = user['token']
	use_vllm(token=token)

	# local chat history (thread-safe)
	context_history = []

	for turn_idx, prompt in enumerate(block['messages']):
		reply = chat_completions(
			prompt=prompt,
			model=SERVING_MODEL,
			token=token,
			context=context_history,
			session_idx=session_idx,
			turn_idx=turn_idx
		)

	signout()
	return

# ====== Main ======

def load_json(filename: str):
	import json

	with open(filename, "r", encoding="utf-8") as f:
		data = json.load(f)
	return data

def main():
	if len(sys.argv) != 3:
		print("Usage: app.py <data_set> <num_parallel_users>")
		sys.exit(0)

	filename = sys.argv[1]
	num_users = int(sys.argv[2])

	blocks = load_json(filename)

	with ThreadPoolExecutor(max_workers=num_users) as executor:
		futures = []

		for session_idx, block in enumerate(blocks):
			futures.append(executor.submit(run_session, session_idx, block))

		for future in as_completed(futures):
			future.result()  # raise exceptions if any
	sys.exit(0)

if __name__ == "__main__":
	main()