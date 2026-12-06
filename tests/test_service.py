import pytest

from loja.exceptions import (
    DadosInvalidosError,
    ProdutoJaExisteError,
    ProdutoNaoEncontradoError,
)
from loja.models import ProdutoImportado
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


def test_cadastrar_produto_rejeita_codigo_duplicado(service: LojaService) -> None:
    service.cadastrar_produto(123, 12.50)

    with pytest.raises(ProdutoJaExisteError):
        service.cadastrar_produto(123, 20.00)


def test_cadastrar_produto_importado_mantem_atributos(service: LojaService) -> None:
    produto = service.cadastrar_produto(123, 200.00, importado=True)

    assert isinstance(produto, ProdutoImportado)
    assert produto.codigo == 123
    assert produto.preco == 200.00
    assert produto.estoque == 0


def test_reajuste_aplica_taxa_apenas_aos_importados(service: LojaService) -> None:
    service.cadastrar_produto(1, 200.00, importado=True)
    service.cadastrar_produto(2, 100.00, importado=False)

    reajustados = service.reajustar_precos_importados(10.5)

    assert reajustados == [{"codigo": 1, "preco": 221.00}]
    assert service._repository.obter(1).preco == 221.00
    assert service._repository.obter(2).preco == 100.00


def test_reajuste_sem_importados_retorna_lista_vazia(service: LojaService) -> None:
    service.cadastrar_produto(1, 200.00)

    assert service.reajustar_precos_importados(10.5) == []


@pytest.mark.parametrize("taxa", [None, "10.5", True, -1, float("inf")])
def test_reajuste_rejeita_taxa_invalida(service: LojaService, taxa) -> None:
    service.cadastrar_produto(1, 200.00, importado=True)

    with pytest.raises(DadosInvalidosError):
        service.reajustar_precos_importados(taxa)

    assert service._repository.obter(1).preco == 200.00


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


@pytest.mark.parametrize("quantidade", [0, -1, 1.5, True, "10"])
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


# def test_saida_maior_que_estoque_resulta_em_negativo(
#     service: LojaService,
# ) -> None:
#     service.cadastrar_produto(123, 12.50)
#     service.entrada_estoque(123, 5)

#     produto = service.saida_estoque(123, 8)

#     assert produto.estoque == -3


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
