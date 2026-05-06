import os

NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
LLM_MODEL = "meta/llama-3.3-70b-instruct"

HF_DATASET_NAME = "nvidia/Nemotron-Personas-Korea"
SAMPLE_SIZE = 200
RANDOM_SEED = 42
