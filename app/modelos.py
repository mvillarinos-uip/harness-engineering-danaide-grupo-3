"""Modelos ORM de la aplicación."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Ticket(Base):
    """Pedido de un cliente registrado por soporte."""

    __tablename__ = "tickets"

    orden_creacion: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    nombre_cliente: Mapped[str] = mapped_column(String(100), nullable=False)
    contacto_cliente: Mapped[str] = mapped_column(String(100), nullable=False)
    categoria: Mapped[str] = mapped_column(String(20), nullable=False)
    prioridad: Mapped[str] = mapped_column(String(10), nullable=False)
    descripcion: Mapped[str] = mapped_column(String(1000), nullable=False)
    estado: Mapped[str] = mapped_column(String(20), nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    responsable: Mapped[str | None] = mapped_column(String(100), nullable=True)
    nota_cierre: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    cerrado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    vence_primera_respuesta: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    vence_resolucion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    nivel: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")

    def __init__(self, **datos: object) -> None:
        """Todo ticket nace en nivel 1 (spec 005, R1), también antes de guardarse."""
        datos.setdefault("nivel", 1)
        super().__init__(**datos)

    respuestas: Mapped[list["Respuesta"]] = relationship(
        back_populates="ticket",
        order_by="[Respuesta.creado_en, Respuesta.orden]",
    )


class Respuesta(Base):
    """Respuesta que el responsable de un ticket deja registrada."""

    __tablename__ = "respuestas"

    orden: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tickets.id"), nullable=False
    )
    autor: Mapped[str] = mapped_column(String(100), nullable=False)
    texto: Mapped[str] = mapped_column(String(1000), nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    ticket: Mapped[Ticket] = relationship(back_populates="respuestas")
