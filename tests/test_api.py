import pytest

from loja.api import create_app
from loja.exceptions import ProdutoNaoEncontradoError
from loja.repository import ProdutoRepository
from loja.service import LojaService


@pytest.fixture
def client():
    service = LojaService(ProdutoRepository())
    app = create_app(service)
    app.config["TESTING"] = True
    return app.test_client(), service


def test_api_saida_estoque_insuficiente_retorna_409(client) -> None:
    http_client, service = client
    service.cadastrar_produto(123, 59.90)
    service.entrada_estoque(123, 5)

    resp = http_client.put("/loja/produto/123/saida", json={"quantidade": 8})

    assert resp.status_code == 409
    assert resp.get_json() == {"erro": "Estoque insuficiente para o produto 123"}
    assert service.consultar_estoque(123) == 5


def test_api_venda_estoque_insuficiente_retorna_409_e_nao_altera_estoque(
    client,
) -> None:
    http_client, service = client
    service.cadastrar_produto(123, 10.00)
    service.cadastrar_produto(456, 20.00)
    service.entrada_estoque(123, 10)
    service.entrada_estoque(456, 2)

    resp = http_client.post(
        "/loja/venda",
        json={
            "itens": [
                {"codigo": 123, "quantidade": 3},
                {"codigo": 456, "quantidade": 5},
            ]
        },
    )

    assert resp.status_code == 409
    assert resp.get_json() == {"erro": "Estoque insuficiente para o produto 456"}
    assert service.consultar_estoque(123) == 10
    assert service.consultar_estoque(456) == 2


def test_api_venda_itens_repetidos_estoque_insuficiente_retorna_409(
    client,
) -> None:
    http_client, service = client
    service.cadastrar_produto(123, 10.00)
    service.entrada_estoque(123, 3)

    resp = http_client.post(
        "/loja/venda",
        json={
            "itens": [
                {"codigo": 123, "quantidade": 2},
                {"codigo": 123, "quantidade": 2},
            ]
        },
    )

    assert resp.status_code == 409
    assert resp.get_json() == {"erro": "Estoque insuficiente para o produto 123"}
    assert service.consultar_estoque(123) == 3


def test_api_cadastrar_produto_preco_zero_retorna_201(client) -> None:
    http_client, _ = client

    resp = http_client.post("/loja/produto", json={"codigo": 123, "preco": 0})

    assert resp.status_code == 201
    assert resp.get_json() == {"codigo": 123, "preco": 0.0, "estoque": 0, "tipo": "NORMAL"}


@pytest.mark.parametrize("preco", [-0.01, -1, -10.5, True, "10", None])
def test_api_cadastrar_produto_preco_invalido_retorna_400_e_nao_cadastra(
    client,
    preco,
) -> None:
    http_client, service = client

    resp = http_client.post("/loja/produto", json={"codigo": 123, "preco": preco})

    assert resp.status_code == 400
    assert "erro" in resp.get_json()
    with pytest.raises(ProdutoNaoEncontradoError):
        service.consultar_estoque(123)


@pytest.mark.parametrize("estoque", [-0.01, -1, -10.5, True, "10", None])
def test_api_cadastrar_produto_estoque_invalido_retorna_400_e_nao_cadastra(
    client,
    estoque,
) -> None:
    http_client, service = client

    resp = http_client.post("/loja/produto", json={"codigo": 123, "preco": 12.0, "estoque":estoque})

    assert resp.status_code == 400
    assert "erro" in resp.get_json()
    with pytest.raises(ProdutoNaoEncontradoError):
        service.consultar_estoque(123)


@pytest.mark.parametrize("quantidade", [0, -1, -5, 1.5, True, "10", None])
def test_api_entrada_quantidade_invalida_retorna_400_e_nao_altera_estoque(
    client,
    quantidade,
) -> None:
    http_client, service = client
    service.cadastrar_produto(123, 59.90)
    service.entrada_estoque(123, 5)

    resp = http_client.put(
        "/loja/produto/123/entrada",
        json={"quantidade": quantidade},
    )

    assert resp.status_code == 400
    assert "erro" in resp.get_json()
    assert service.consultar_estoque(123) == 5


@pytest.mark.parametrize("quantidade", [0, -1, -5, 1.5, True, "10", None])
def test_api_saida_quantidade_invalida_retorna_400_e_nao_altera_estoque(
    client,
    quantidade,
) -> None:
    http_client, service = client
    service.cadastrar_produto(123, 59.90)
    service.entrada_estoque(123, 5)

    resp = http_client.put(
        "/loja/produto/123/saida",
        json={"quantidade": quantidade},
    )

    assert resp.status_code == 400
    assert "erro" in resp.get_json()
    assert service.consultar_estoque(123) == 5


@pytest.mark.parametrize("quantidade", [0, -1, -5, 1.5, True, "10", None])
def test_api_venda_quantidade_invalida_retorna_400_e_nao_altera_estoque(
    client,
    quantidade,
) -> None:
    http_client, service = client
    service.cadastrar_produto(123, 10.00)
    service.cadastrar_produto(456, 20.00)
    service.entrada_estoque(123, 10)
    service.entrada_estoque(456, 10)

    resp = http_client.post(
        "/loja/venda",
        json={
            "itens": [
                {"codigo": 123, "quantidade": 2},
                {"codigo": 456, "quantidade": quantidade},
            ]
        },
    )

    assert resp.status_code == 400
    assert "erro" in resp.get_json()
    assert service.consultar_estoque(123) == 10
    assert service.consultar_estoque(456) == 10
