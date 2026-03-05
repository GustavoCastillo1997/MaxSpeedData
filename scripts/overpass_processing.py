import os
import json
import time
import glob
import logging
import pandas as pd
import requests
from tqdm import tqdm

# Configurações
CACHE_FILE = "cache_overpass.json"
CHECKPOINT_FILE = "checkpoint.json"
LOG_FILE = "processamento.log"
CHECKPOINT_INTERVAL = 500

# Setup de logging
logging.basicConfig(filename=LOG_FILE, level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

# Carrega cache e checkpoint
if os.path.exists(CACHE_FILE):
    with open(CACHE_FILE, "r", encoding="utf-8") as f:
        cache = json.load(f)
else:
    cache = {}

if os.path.exists(CHECKPOINT_FILE):
    with open(CHECKPOINT_FILE, "r", encoding="utf-8") as f:
        checkpoint = json.load(f)
else:
    checkpoint = {"file_index": 0, "row_index": 0}

# Função aprimorada de consulta ao Overpass
def get_overpass_data(lat, lon, radius=30):
    key = f"overpass_{lat}_{lon}"
    if key in cache:
        return cache[key]

    url = "https://overpass-api.de/api/interpreter"
    query = f"""
    [out:json];
    (
      way(around:{radius},{lat},{lon})["highway"]["maxspeed"];
      node(around:{radius},{lat},{lon})["maxspeed"];
    );
    out tags;
    """

    try:
        response = requests.post(url, data=query.encode('utf-8'), timeout=60)
        response.raise_for_status()
        data = response.json()
        elements = data.get("elements", [])

        if not elements:
            result = None
        else:
            found = None
            for element in elements:
                tags = element.get("tags", {})
                if tags.get("maxspeed") or tags.get("surface"):
                    found = {
                        "maxspeed": tags.get("maxspeed"),
                        "surface": tags.get("surface"),
                        "name": tags.get("name")
                    }
                    break
            if not found:
                tags = elements[0].get("tags", {})
                found = {
                    "maxspeed": tags.get("maxspeed"),
                    "surface": tags.get("surface"),
                    "name": tags.get("name")
                }
            result = found

        cache[key] = result
        return result
    except Exception as e:
        logging.error(f"Overpass error lat={lat} lon={lon} -> {e}")
        return None

# Salvar progresso
def save_cache_checkpoint():
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    with open(CHECKPOINT_FILE, "w", encoding="utf-8") as f:
        json.dump(checkpoint, f, ensure_ascii=False, indent=2)
    logging.info(f"Checkpoint salvo: file_index={checkpoint['file_index']} row_index={checkpoint['row_index']}")

# Processamento dos arquivos
def process_batches():
    files = sorted(glob.glob("C:\\Users\\Gustavo\\Documentos\\maxspeed\\df_*.xlsx"))
    total_files = len(files)
    logging.info(f"Iniciando processamento de {total_files} arquivos")

    for i in range(checkpoint["file_index"], total_files):
        file = files[i]
        logging.info(f"Processando arquivo {i+1}/{total_files}: {file}")

        df = pd.read_excel(file)

        df[['lat', 'lon']] = df['LATLONG'].str.split(',', expand=True)
        df['lat'] = df['lat'].astype(float)
        df['long'] = df['lon'].astype(float)

        for col in ["name", "maxspeed", "surface"]:
            if col not in df.columns:
                df[col] = None

        start_row = checkpoint["row_index"] if i == checkpoint["file_index"] else 0
        total_rows = len(df)

        for idx in tqdm(range(start_row, total_rows), desc=f"Linhas {file}"):
            lat = df.at[idx, "lat"]
            lon = df.at[idx, "long"]

            dados_overpass = get_overpass_data(lat, lon)
            maxspeed = dados_overpass.get("maxspeed") if dados_overpass else None
            surface = dados_overpass.get("surface") if dados_overpass else None
            name = dados_overpass.get("name") if dados_overpass else None

            df.at[idx, "name"] = name
            df.at[idx, "maxspeed"] = maxspeed
            df.at[idx, "surface"] = surface

            if (idx + 1) % CHECKPOINT_INTERVAL == 0:
                df.to_excel(file, index=False)
                checkpoint["file_index"] = i
                checkpoint["row_index"] = idx + 1
                save_cache_checkpoint()

            time.sleep(1.0)  # respeita limites do Overpass

        df.to_excel(file, index=False)
        checkpoint["file_index"] = i + 1
        checkpoint["row_index"] = 0
        save_cache_checkpoint()
        logging.info(f"Arquivo {file} processado e salvo.")

    logging.info("Processamento finalizado!")

if __name__ == "__main__":
    process_batches()
