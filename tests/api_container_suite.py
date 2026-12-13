"""Suíte de testes da API REST executada contra o container Docker em execução."""

import os

import requests

API_BASE_URL = os.environ.get("API_BASE_URL", "http://127.0.0.1:5000")
TIMEOUT = 5


def test_endpoint_cadastrar_produto() -> None:
    resp = requests.post(
        f"{API_BASE_URL}/loja/produto",
        json={"codigo": 1001, "preco": 19.90},
        timeout=TIMEOUT,
    )
    assert resp.status_code == 201
    assert resp.json() == {"codigo": 1001, "preco": 19.90, "estoque": 0}

    dup = requests.post(
        f"{API_BASE_URL}/loja/produto",
        json={"codigo": 1001, "preco": 25.00},
        timeout=TIMEOUT,
    )
    assert dup.status_code == 409
    assert "erro" in dup.json()


def test_endpoint_consultar_estoque() -> None:
    cadastro = requests.post(
        f"{API_BASE_URL}/loja/produto",
        json={"codigo": 1002, "preco": 10.00},
        timeout=TIMEOUT,
    )
    assert cadastro.status_code == 201

    entrada = requests.put(
        f"{API_BASE_URL}/loja/produto/1002/entrada",
        json={"quantidade": 7},
        timeout=TIMEOUT,
    )
    assert entrada.status_code == 200

    resp = requests.get(
        f"{API_BASE_URL}/loja/produto/1002/estoque",
        timeout=TIMEOUT,
    )
    assert resp.status_code == 200
    assert resp.json() == {"codigo": 1002, "estoque": 7}

    inexistente = requests.get(
        f"{API_BASE_URL}/loja/produto/99999/estoque",
        timeout=TIMEOUT,
    )
    assert inexistente.status_code == 404


def test_endpoint_entrada_estoque() -> None:
    cadastro = requests.post(
        f"{API_BASE_URL}/loja/produto",
        json={"codigo": 1003, "preco": 15.00},
        timeout=TIMEOUT,
    )
    assert cadastro.status_code == 201

    resp = requests.put(
        f"{API_BASE_URL}/loja/produto/1003/entrada",
        json={"quantidade": 12},
        timeout=TIMEOUT,
    )
    assert resp.status_code == 200
    assert resp.json() == {"codigo": 1003, "estoque": 12}


def test_endpoint_saida_estoque() -> None:
    cadastro = requests.post(
        f"{API_BASE_URL}/loja/produto",
        json={"codigo": 1004, "preco": 30.00},
        timeout=TIMEOUT,
    )
    assert cadastro.status_code == 201

    entrada = requests.put(
        f"{API_BASE_URL}/loja/produto/1004/entrada",
        json={"quantidade": 10},
        timeout=TIMEOUT,
    )
    assert entrada.status_code == 200

    saida = requests.put(
        f"{API_BASE_URL}/loja/produto/1004/saida",
        json={"quantidade": 4},
        timeout=TIMEOUT,
    )
    assert saida.status_code == 200
    assert saida.json() == {"codigo": 1004, "estoque": 6}

    insuficiente = requests.put(
        f"{API_BASE_URL}/loja/produto/1004/saida",
        json={"quantidade": 20},
        timeout=TIMEOUT,
    )
    assert insuficiente.status_code == 409
    assert "erro" in insuficiente.json()


def test_endpoint_realizar_venda() -> None:
    resp_p1 = requests.post(
        f"{API_BASE_URL}/loja/produto",
        json={"codigo": 1005, "preco": 10.00},
        timeout=TIMEOUT,
    )
    resp_p2 = requests.post(
        f"{API_BASE_URL}/loja/produto",
        json={"codigo": 1006, "preco": 2.50},
        timeout=TIMEOUT,
    )
    assert resp_p1.status_code == 201
    assert resp_p2.status_code == 201

    requests.put(
        f"{API_BASE_URL}/loja/produto/1005/entrada",
        json={"quantidade": 10},
        timeout=TIMEOUT,
    ).raise_for_status()
    requests.put(
        f"{API_BASE_URL}/loja/produto/1006/entrada",
        json={"quantidade": 10},
        timeout=TIMEOUT,
    ).raise_for_status()

    venda = requests.post(
        f"{API_BASE_URL}/loja/venda",
        json={
            "itens": [
                {"codigo": 1005, "quantidade": 2},
                {"codigo": 1006, "quantidade": 4},
            ]
        },
        timeout=TIMEOUT,
    )
    assert venda.status_code == 201
    dados = venda.json()
    assert dados["total"] == 30.0
    assert dados["itens"] == [
        {"codigo": 1005, "quantidade": 2, "subtotal": 20.0, "estoque": 8},
        {"codigo": 1006, "quantidade": 4, "subtotal": 10.0, "estoque": 6},
    ]

def test_endpoint_venda_itens_repetidos_estoque_insuficiente_retorna_409() -> None:
    resp_p1 = requests.post(
        f"{API_BASE_URL}/loja/produto",
        json={"codigo": 1007, "preco": 10.00},
        timeout=TIMEOUT,
    )
    resp_p2 = requests.post(
        f"{API_BASE_URL}/loja/produto",
        json={"codigo": 1008, "preco": 20.00},
        timeout=TIMEOUT,
    )
    assert resp_p1.status_code == 201
    assert resp_p2.status_code == 201

    requests.put(
        f"{API_BASE_URL}/loja/produto/1007/entrada",
        json={"quantidade": 8},
        timeout=TIMEOUT,
    ).raise_for_status()
    requests.put(
        f"{API_BASE_URL}/loja/produto/1008/entrada",
        json={"quantidade": 10},
        timeout=TIMEOUT,
    ).raise_for_status()

    venda = requests.post(
        f"{API_BASE_URL}/loja/venda",
        json={
            "itens": [
                {"codigo": 1007, "quantidade": 5},
                {"codigo": 1008, "quantidade": 2},
                {"codigo": 1007, "quantidade": 5},
            ]
        },
        timeout=TIMEOUT,
    )
    assert venda.status_code == 409
    assert venda.json() == {"erro": "Estoque insuficiente para o produto 1007"}

    est_1007 = requests.get(
        f"{API_BASE_URL}/loja/produto/1007/estoque",
        timeout=TIMEOUT,
    )
    est_1008 = requests.get(
        f"{API_BASE_URL}/loja/produto/1008/estoque",
        timeout=TIMEOUT,
    )
    assert est_1007.status_code == 200
    assert est_1007.json() == {"codigo": 1007, "estoque": 8}
    assert est_1008.status_code == 200
    assert est_1008.json() == {"codigo": 1008, "estoque": 10}
