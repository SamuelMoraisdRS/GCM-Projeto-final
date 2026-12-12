import pytest

from loja.exceptions import (
    DadosInvalidosError,
    EstoqueInsuficienteError,
    ProdutoJaExisteError,
    ProdutoNaoEncontradoError,
)
from loja.repository import ProdutoRepository
from loja.service import LojaService


@pytest.fixture
def service() -> LojaService:
    return LojaService(ProdutoRepository())


def test_cadastrar_produto_inicia_estoque_em_zero(service: LojaService) -> None:
    produto = service.cadastrar_produto(123, 12.50)

    assert produto.codigo == 123
    assert produto.preco == 12.50
    assert produto.estoque == 0


def test_cadastrar_produto_aceita_preco_zero(service: LojaService) -> None:
    produto = service.cadastrar_produto(123, 0)

    assert produto.codigo == 123
    assert produto.preco == 0.0
    assert produto.estoque == 0


@pytest.mark.parametrize(
    "preco",
    [-0.01, -1, -10.5, True, "10", None, float("nan"), float("inf")],
)
def test_cadastrar_produto_rejeita_preco_invalido(
    service: LojaService,
    preco,
) -> None:
    with pytest.raises(DadosInvalidosError):
        service.cadastrar_produto(123, preco)

    with pytest.raises(ProdutoNaoEncontradoError):
        service.consultar_estoque(123)


def test_cadastrar_produto_rejeita_codigo_duplicado(service: LojaService) -> None:
    service.cadastrar_produto(123, 12.50)

    with pytest.raises(ProdutoJaExisteError):
        service.cadastrar_produto(123, 20.00)


def test_consultar_estoque_retorna_quantidade(service: LojaService) -> None:
    service.cadastrar_produto(123, 12.50)
    service.entrada_estoque(123, 7)

    assert service.consultar_estoque(123) == 7


def test_consultar_estoque_rejeita_produto_inexistente(
    service: LojaService,
) -> None:
    with pytest.raises(ProdutoNaoEncontradoError):
        service.consultar_estoque(999)


def test_entrada_atualiza_estoque(service: LojaService) -> None:
    service.cadastrar_produto(123, 12.50)

    produto = service.entrada_estoque(123, 10)

    assert produto.estoque == 10
    assert service.consultar_estoque(123) == 10


def test_entrada_rejeita_produto_inexistente(service: LojaService) -> None:
    with pytest.raises(ProdutoNaoEncontradoError):
        service.entrada_estoque(999, 10)


@pytest.mark.parametrize("quantidade", [0, -1, 1.5, True, "10", None])
def test_entrada_rejeita_quantidade_invalida(
    service: LojaService,
    quantidade,
) -> None:
    service.cadastrar_produto(123, 12.50)

    with pytest.raises(DadosInvalidosError):
        service.entrada_estoque(123, quantidade)

    assert service.consultar_estoque(123) == 0


def test_saida_atualiza_estoque(service: LojaService) -> None:
    service.cadastrar_produto(123, 12.50)
    service.entrada_estoque(123, 10)

    produto = service.saida_estoque(123, 4)

    assert produto.estoque == 6
    assert service.consultar_estoque(123) == 6


def test_saida_rejeita_produto_inexistente(service: LojaService) -> None:
    with pytest.raises(ProdutoNaoEncontradoError):
        service.saida_estoque(999, 1)


@pytest.mark.parametrize("quantidade", [0, -1, 1.5, True, "10", None])
def test_saida_rejeita_quantidade_invalida(
    service: LojaService,
    quantidade,
) -> None:
    service.cadastrar_produto(123, 12.50)
    service.entrada_estoque(123, 5)

    with pytest.raises(DadosInvalidosError):
        service.saida_estoque(123, quantidade)

    assert service.consultar_estoque(123) == 5


def test_saida_maior_que_estoque_rejeita_estoque_negativo(
    service: LojaService,
) -> None:
    service.cadastrar_produto(123, 12.50)
    service.entrada_estoque(123, 5)

    with pytest.raises(
        EstoqueInsuficienteError,
        match=r"^Estoque insuficiente para o produto 123$",
    ):
        service.saida_estoque(123, 8)

    assert service.consultar_estoque(123) == 5


def test_venda_baixa_itens_e_calcula_total(service: LojaService) -> None:
    service.cadastrar_produto(123, 10.00)
    service.cadastrar_produto(456, 2.50)
    service.entrada_estoque(123, 10)
    service.entrada_estoque(456, 10)

    venda = service.realizar_venda(
        [
            {"codigo": 123, "quantidade": 2},
            {"codigo": 456, "quantidade": 4},
        ]
    )

    assert venda["total"] == 30.0
    assert service.consultar_estoque(123) == 8
    assert service.consultar_estoque(456) == 6


def test_venda_com_produto_inexistente(
    service: LojaService,
) -> None:
    service.cadastrar_produto(123, 10.00)
    service.cadastrar_produto(456, 2.50)
    service.entrada_estoque(123, 10)
    service.entrada_estoque(456, 10)

    with pytest.raises(ProdutoNaoEncontradoError):
        service.realizar_venda(
            [
                {"codigo": 123, "quantidade": 2},
                {"codigo": 999, "quantidade": 1},
            ]
        )

    assert service.consultar_estoque(123) == 10
    assert service.consultar_estoque(456) == 10


def test_venda_com_estoque_insuficiente_nao_altera_estoque(
    service: LojaService,
) -> None:
    service.cadastrar_produto(123, 10.00)
    service.cadastrar_produto(456, 2.50)
    service.entrada_estoque(123, 10)
    service.entrada_estoque(456, 3)

    with pytest.raises(
        EstoqueInsuficienteError,
        match=r"^Estoque insuficiente para o produto 456$",
    ):
        service.realizar_venda(
            [
                {"codigo": 123, "quantidade": 2},
                {"codigo": 456, "quantidade": 5},
            ]
        )

    assert service.consultar_estoque(123) == 10
    assert service.consultar_estoque(456) == 3


def test_venda_itens_repetidos_com_estoque_insuficiente_nao_altera_estoque(
    service: LojaService,
) -> None:
    service.cadastrar_produto(123, 10.00)
    service.entrada_estoque(123, 3)

    with pytest.raises(
        EstoqueInsuficienteError,
        match=r"^Estoque insuficiente para o produto 123$",
    ):
        service.realizar_venda(
            [
                {"codigo": 123, "quantidade": 2},
                {"codigo": 123, "quantidade": 2},
            ]
        )

    assert service.consultar_estoque(123) == 3


@pytest.mark.parametrize("quantidade", [0, -1, 1.5, True, "10", None])
def test_venda_rejeita_quantidade_invalida_nao_altera_estoque(
    service: LojaService,
    quantidade,
) -> None:
    service.cadastrar_produto(123, 10.00)
    service.cadastrar_produto(456, 2.50)
    service.entrada_estoque(123, 10)
    service.entrada_estoque(456, 10)

    with pytest.raises(DadosInvalidosError):
        service.realizar_venda(
            [
                {"codigo": 123, "quantidade": 2},
                {"codigo": 456, "quantidade": quantidade},
            ]
        )

    assert service.consultar_estoque(123) == 10
    assert service.consultar_estoque(456) == 10
