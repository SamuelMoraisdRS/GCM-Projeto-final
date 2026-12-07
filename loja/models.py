"""Modelos de domínio do sistema de loja."""

from dataclasses import dataclass
from enum import Enum


class TipoProduto(str, Enum):
    """Tipos de produto aceitos no cadastro."""

    NORMAL = "NORMAL"
    DESTAQUE = "DESTAQUE"
    IMPORTADO = "IMPORTADO"


@dataclass
class Produto:
    """Representa um produto da loja com código, preço, estoque e tipo.

    O atributo ``popularidade`` só tem significado para produtos do tipo
    ``DESTAQUE``; nos demais tipos permanece em zero.
    """

    codigo: int
    preco: float
    estoque: int = 0
    tipo: TipoProduto = TipoProduto.NORMAL
    popularidade: int = 0
