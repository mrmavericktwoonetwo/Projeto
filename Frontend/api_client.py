"""Cliente HTTP do frontend: funções que conversam com o backend FastAPI.

Toda a comunicação com o backend passa por aqui. O endereço vem da variável
de ambiente API_URL (no docker-compose, http://backend:8000), graças à rede
interna do Docker.
"""
import os

import requests

API_URL = os.getenv("API_URL", "http://localhost:8000")
TIMEOUT = 8  # segundos (apoia o REQNF03)


# ---------- autenticação ----------
def login(email: str, senha: str) -> dict:
    r = requests.post(f"{API_URL}/auth/login",
                      json={"email": email, "senha": senha}, timeout=TIMEOUT)
    if r.status_code == 401:
        raise ValueError("E-mail ou senha inválidos.")
    r.raise_for_status()
    return r.json()


def listar_funcionarios() -> list[dict]:
    r = requests.get(f"{API_URL}/auth/funcionarios", timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


# ---------- pacientes ----------
def listar_pacientes(busca: str | None = None) -> list[dict]:
    params = {"busca": busca} if busca else {}
    r = requests.get(f"{API_URL}/pacientes/", params=params, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def cadastrar_paciente(payload: dict) -> dict:
    r = requests.post(f"{API_URL}/pacientes/", json=payload, timeout=TIMEOUT)
    if r.status_code == 409:
        raise ValueError("Já existe paciente com este CPF.")
    if r.status_code == 422:
        raise ValueError("Dados inválidos (verifique o CPF: 11 dígitos, só números).")
    r.raise_for_status()
    return r.json()


def editar_paciente(paciente_id: int, campos: dict) -> dict:
    r = requests.put(f"{API_URL}/pacientes/{paciente_id}", json=campos, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def historico_paciente(paciente_id: int) -> list[dict]:
    r = requests.get(f"{API_URL}/pacientes/{paciente_id}/historico", timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def anexos_paciente(paciente_id: int) -> list[dict]:
    r = requests.get(f"{API_URL}/pacientes/{paciente_id}/anexos", timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def adicionar_anexo(paciente_id: int, categoria: str, nome: str, kb: float) -> dict:
    r = requests.post(f"{API_URL}/pacientes/{paciente_id}/anexos",
                      json={"categoria": categoria, "nome": nome, "kb": kb}, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


# ---------- consultas ----------
def listar_consultas(inicio: str | None = None, fim: str | None = None) -> list[dict]:
    params = {}
    if inicio:
        params["inicio"] = inicio
    if fim:
        params["fim"] = fim
    r = requests.get(f"{API_URL}/consultas/", params=params, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def agendar_consulta(payload: dict) -> dict:
    r = requests.post(f"{API_URL}/consultas/", json=payload, timeout=TIMEOUT)
    if r.status_code == 409:
        raise ValueError("Horário já ocupado para este dentista.")
    r.raise_for_status()
    return r.json()


def atualizar_consulta(consulta_id: int, status: str) -> dict:
    r = requests.patch(f"{API_URL}/consultas/{consulta_id}",
                       json={"status": status}, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()
