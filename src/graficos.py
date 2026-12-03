from pathlib import Path

import matplotlib.pyplot as plt

FUENTE = "Fuente: SIPCOP-M, San Sebastián, 2025. Elaboración propia."


def finalizar(fig, ax=None, titulo="", xlabel="", ylabel="", fuente=True):
    if titulo:
        fig.suptitle(titulo)
    if ax is not None:
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
    if fuente:
        fig.text(0.5, 0.01, FUENTE, ha="center", fontsize=8)
    fig.tight_layout(rect=[0, 0.04, 1, 0.96])


def save(fig, path_png, path_pdf=None):
    fig.savefig(path_png, dpi=300, bbox_inches="tight")
    if path_pdf:
        fig.savefig(path_pdf, bbox_inches="tight")
    plt.close(fig)
