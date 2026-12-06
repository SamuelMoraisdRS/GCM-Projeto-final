"""Pacote principal do sistema de controle de produtos e estoque."""

from loja.exceptions import (
    DadosInvalidosError,
    EstoqueInsuficienteError,
    LojaError,
    ProdutoJaExisteError,
    ProdutoNaoEncontradoError,
)
from loja.models import Produto, ProdutoDestaque
from loja.repository import ProdutoRepository
from loja.service import LojaService

__all__ = [
    "DadosInvalidosError",
    "EstoqueInsuficienteError",
    "LojaError",
    "LojaService",
    "Produto",
    "ProdutoDestaque",
    "ProdutoJaExisteError",
    "ProdutoNaoEncontradoError",
    "ProdutoRepository",
]
