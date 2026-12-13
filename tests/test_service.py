import pytest

from loja.exceptions import (
    DadosInvalidosError,
    EstoqueInsuficienteError,
    ProdutoJaExisteError,
    ProdutoNaoEncontradoError,
)
from loja.models import TipoProduto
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

@pytest.mark.parametrize(
    "estoque",
    [-0.01, -1, -10.5, True, "10", None, float("nan"), float("inf")],
)
def test_cadastrar_produto_rejeita_estoque_invalido(
    service: LojaService,
    estoque,
) -> None:
    with pytest.raises(DadosInvalidosError):
        service.cadastrar_produto(123, estoque)

    with pytest.raises(ProdutoNaoEncontradoError):
        service.consultar_estoque(123)


def test_cadastrar_produto_rejeita_codigo_duplicado(service: LojaService) -> None:
    service.cadastrar_produto(123, 12.50)

    with pytest.raises(ProdutoJaExisteError):
        service.cadastrar_produto(123, 20.00)


def test_cadastrar_produto_importado_mantem_atributos(service: LojaService) -> None:
    produto = service.cadastrar_produto(123, 200.00, tipo=TipoProduto.IMPORTADO)

    assert produto.tipo is TipoProduto.IMPORTADO
    assert produto.codigo == 123
    assert produto.preco == 200.00
    assert produto.estoque == 0
    assert produto.popularidade == 0


def test_reajuste_aplica_taxa_apenas_aos_importados(service: LojaService) -> None:
    service.cadastrar_produto(1, 200.00, tipo=TipoProduto.IMPORTADO)
    service.cadastrar_produto(2, 100.00)
    service.cadastrar_produto(3, 50.00, tipo=TipoProduto.DESTAQUE)

    reajustados = service.reajustar_precos_importados(10.5)

    assert reajustados == [{"codigo": 1, "preco": 221.00}]
    assert service._repository.obter(1).preco == 221.00
    assert service._repository.obter(2).preco == 100.00
    assert service._repository.obter(3).preco == 50.00


def test_reajuste_sem_importados_retorna_lista_vazia(service: LojaService) -> None:
    service.cadastrar_produto(1, 200.00)

    assert service.reajustar_precos_importados(10.5) == []


@pytest.mark.parametrize("taxa", [None, "10.5", True, -1, float("inf")])
def test_reajuste_rejeita_taxa_invalida(service: LojaService, taxa) -> None:
    service.cadastrar_produto(1, 200.00, tipo=TipoProduto.IMPORTADO)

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
def test_cadastrar_produto_sem_tipo_e_normal(service: LojaService) -> None:
    produto = service.cadastrar_produto(1, 10.00)

    assert produto.tipo is TipoProduto.NORMAL
    assert produto.popularidade == 0


def test_cadastrar_produto_destaque_inicia_popularidade_em_10(
    service: LojaService,
) -> None:
    produto = service.cadastrar_produto(1, 10.00, tipo=TipoProduto.DESTAQUE)

    assert produto.tipo is TipoProduto.DESTAQUE
    assert produto.popularidade == service.POPULARIDADE_INICIAL == 10


@pytest.mark.parametrize("tipo", ["PROMOCAO", "", 123, 1.5, True, [], {}])
def test_cadastrar_produto_rejeita_tipo_invalido(service: LojaService, tipo) -> None:
    with pytest.raises(DadosInvalidosError):
        service.cadastrar_produto(1, 10.00, tipo=tipo)

    with pytest.raises(ProdutoNaoEncontradoError):
        service.consultar_estoque(1)


@pytest.mark.parametrize("tipo", ["normal", "Destaque", " importado "])
def test_cadastrar_produto_aceita_tipo_texto_sem_diferir_maiusculas(
    service: LojaService,
    tipo,
) -> None:
    produto = service.cadastrar_produto(1, 10.00, tipo=tipo)

    assert produto.tipo is TipoProduto(tipo.strip().upper())


def test_venda_pontua_popularidade_do_produto_destaque(
    service: LojaService,
) -> None:
    service.cadastrar_produto(1, 10.00, tipo=TipoProduto.DESTAQUE)
    service.entrada_estoque(1, 25)

    venda = service.realizar_venda([{"codigo": 1, "quantidade": 25}])

    assert venda["itens"][0]["popularidade"] == 12
    assert service.consultar_popularidade(1) == 12


def test_venda_com_menos_de_dez_unidades_nao_pontua(
    service: LojaService,
) -> None:
    service.cadastrar_produto(1, 10.00, tipo=TipoProduto.DESTAQUE)
    service.entrada_estoque(1, 9)

    venda = service.realizar_venda([{"codigo": 1, "quantidade": 9}])

    assert venda["itens"][0]["popularidade"] == 10
    assert service.consultar_popularidade(1) == 10


def test_venda_pontua_pela_demanda_total_do_produto(
    service: LojaService,
) -> None:
    service.cadastrar_produto(1, 10.00, tipo=TipoProduto.DESTAQUE)
    service.entrada_estoque(1, 12)

    service.realizar_venda(
        [
            {"codigo": 1, "quantidade": 6},
            {"codigo": 1, "quantidade": 6},
        ]
    )

    assert service.consultar_popularidade(1) == 11


def test_venda_de_produto_normal_nao_gera_popularidade(
    service: LojaService,
) -> None:
    service.cadastrar_produto(1, 10.00)
    service.cadastrar_produto(2, 10.00, tipo=TipoProduto.DESTAQUE)
    service.entrada_estoque(1, 20)
    service.entrada_estoque(2, 20)

    venda = service.realizar_venda(
        [
            {"codigo": 1, "quantidade": 20},
            {"codigo": 2, "quantidade": 10},
        ]
    )

    assert "popularidade" not in venda["itens"][0]
    assert venda["itens"][1]["popularidade"] == 11
    assert service._repository.obter(1).popularidade == 0


def test_consultar_popularidade_exige_produto_destaque(
    service: LojaService,
) -> None:
    service.cadastrar_produto(1, 10.00, tipo=TipoProduto.IMPORTADO)

    with pytest.raises(DadosInvalidosError):
        service.consultar_popularidade(1)


def test_consultar_popularidade_rejeita_produto_inexistente(
    service: LojaService,
) -> None:
    with pytest.raises(ProdutoNaoEncontradoError):
        service.consultar_popularidade(999)
