import re
import json
import sys
from collections import defaultdict

def parse_file(input_file):
    # --- Patterns ---
    session_header_pattern = re.compile(
        r"\[Session\s+(\d+)\]\s+(?:started\s+for|Started\s+with)\s+(\d+)\s+turns",
        re.IGNORECASE
    )

    inference_engine_pattern = re.compile(
        r"\[Session\s+(\d+)\]\[Turn\s+(\d+)\]\s+inference_engine=([\deE\.\-]+)"
    )

    engine_pattern = re.compile(
        r"\[Session\s+(\d+)\]\[Turn\s+(\d+)\]\s+engine=([\deE\.\-]+)"
    )

    vllm_pattern = re.compile(
        r"\[Session\s+(\d+)\]\[Turn\s+(\d+)\]\s+vllm=([\deE\.\-]+)"
    )

    detailed_pattern = re.compile(
        r"\[Session\s+(\d+)\]\[Turn\s+(\d+)\]\s+"
        r"put1=([\deE\.\-]+)\s+get=([\deE\.\-]+)\s+"
        r"rest=([\deE\.\-]+)\s+put2=([\deE\.\-]+)\s+total=([\deE\.\-]+)"
    )

    throughput_pattern = re.compile(
        r"Avg prompt throughput:\s*([\d\.]+)\s*tokens/s,\s*"
        r"Avg generation throughput:\s*([\d\.]+)\s*tokens/s"
    )

    runtime_pattern = re.compile(
        r"Total runtime \(seconds\):\s*(\d+)"
    )

    # --- Storage ---
    sessions = defaultdict(lambda: {
        "declared_turns": None,
        "turn_data": defaultdict(dict)
    })

    known_sessions = set()

    prompt_throughputs = []
    generation_throughputs = []
    total_runtime = None

    # --- Parse file ---
    with open(input_file, "r", encoding="ISO-8859-1") as f:
        for line in f:
            line = line.strip()

            # --- Session header ---
            header_match = session_header_pattern.search(line)
            if header_match:
                session_id, declared_turns = header_match.groups()
                sessions[session_id]["declared_turns"] = int(declared_turns)
                known_sessions.add(session_id)
                continue

            # --- inference_engine ---
            inference_engine_match = inference_engine_pattern.search(line)
            if inference_engine_match:
                session_id, turn, inference_engine = inference_engine_match.groups()
                if session_id not in known_sessions:
                    continue
                turn = int(turn)
                sessions[session_id]["turn_data"][turn]["inference_engine"] = float(inference_engine)
                continue

            # --- vllm ---
            vllm_match = vllm_pattern.search(line)
            if vllm_match:
                session_id, turn, vllm = vllm_match.groups()
                if session_id not in known_sessions:
                    continue
                turn = int(turn)
                sessions[session_id]["turn_data"][turn]["vllm"] = float(vllm)
                continue

            # --- engine ---
            engine_match = engine_pattern.search(line)
            if engine_match:
                session_id, turn, engine = engine_match.groups()
                if session_id not in known_sessions:
                    continue
                turn = int(turn)
                sessions[session_id]["turn_data"][turn]["engine"] = float(engine)
                continue

            # --- detailed ---
            detailed_match = detailed_pattern.search(line)
            if detailed_match:
                session_id, turn, put1, get, rest, put2, total = detailed_match.groups()
                if session_id not in known_sessions:
                    continue

                turn = int(turn)
                turn_dict = sessions[session_id]["turn_data"][turn]

                turn_dict["put1"] = float(put1)
                turn_dict["get"] = float(get)
                turn_dict["rest"] = float(rest)
                turn_dict["put2"] = float(put2)
                turn_dict["total"] = float(total)

            # --- throughput ---
            throughput_match = throughput_pattern.search(line)
            if throughput_match:
                prompt, generation = throughput_match.groups()
                prompt_throughputs.append(float(prompt))
                generation_throughputs.append(float(generation))
                continue

            # --- total runtime ---
            runtime_match = runtime_pattern.search(line)
            if runtime_match:
                total_runtime = int(runtime_match.group(1))
                continue

    # --- Validate sessions ---
    valid_sessions = []

    for session_id, session_data in sessions.items():

        if session_id == "0":
            continue

        declared = session_data["declared_turns"]
        if declared is None:
            print(f"Skipping session {session_id}: missing declared_turns")
            continue

        turns_output = []
        invalid_turns = []

        for turn, data in session_data["turn_data"].items():

            required_fields = ["engine", "vllm", "rest", "inference_engine", "put1", "get", "put2", "total"]
            optional_fields = []
            missing_fields = [f for f in required_fields if f not in data]

            if missing_fields:
                invalid_turns.append((turn, missing_fields))
                continue

            engine = data.get("engine")
            vllm = data.get("vllm")

            openwebui_time = data["rest"] - data["inference_engine"]

            # adjust vllm ONLY if both exist
            if vllm is not None and engine is not None:
                vllm_adjusted = data["rest"] - openwebui_time - engine
                engine_adjusted = engine
            else:
                vllm_adjusted = None
                engine_adjusted = None

            turn_entry = {
                "turn": turn,
                "put1": data["put1"],
                "get": data["get"],
                "openwebui": openwebui_time,
                "vllm": vllm_adjusted,
                "engine": engine_adjusted,
                "put2": data["put2"],
                "total": data["total"]
            }

            # optional: remove None values
            # turn_entry = {k: v for k, v in turn_entry.items() if v is not None}
            turns_output.append(turn_entry)

        turns_output.sort(key=lambda x: x["turn"])

        # --- Error reporting ---
        if invalid_turns:
            print(f"Session {session_id} has invalid turns:")
            for turn, fields in invalid_turns:
                print(f"  Turn {turn} missing fields: {', '.join(fields)}")

        if len(turns_output) != declared:
            print(
                f"Removing session {session_id}: "
                f"declared={declared}, valid_turns={len(turns_output)}"
            )
            continue

        valid_sessions.append({
            "session_id": int(session_id),
            "declared_turns": declared,
            "turns": turns_output
        })

    avg_prompt_throughputs = (
        sum(prompt_throughputs) / len(prompt_throughputs)
        if prompt_throughputs else 0
    )

    avg_generation_throughputs = (
        sum(generation_throughputs) / len(generation_throughputs)
        if generation_throughputs else 0
    )

    return {
        "total_runtime": total_runtime,
        "avg_prompt_throughputs": avg_prompt_throughputs,
        "avg_generation_throughputs": avg_generation_throughputs,
        "sessions": valid_sessions
    }

def main():
    if len(sys.argv) < 2:
        print("Usage: python script.py <input_file> [output_file]")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else "output.json"

    data = parse_file(input_file)

    with open(output_file, "w") as f:
        json.dump(data, f, indent=4)

    print(f"Filtered data written to {output_file}")


if __name__ == "__main__":
    main()