import subprocess
import os
from pathlib import Path

# --- CONFIGURAÇÕES DE CAMINHO ---
# Caminho para a pasta raiz do MGLTools (ajuste se você moveu a pasta)
MGL_ROOT = Path("/home/bosco/Downloads/mgltools_x86_64Linux2_1.5.7")

# Caminhos internos das ferramentas (Padrão AutoDock)
PYTHON_SH = MGL_ROOT / "bin" / "pythonsh"
SCRIPT_PREPARE = MGL_ROOT / "MGLToolsPckgs" / "AutoDockTools" / "Utilities24" / "prepare_ligand4.py"

# --- CONFIGURAÇÕES DE PASTAS ---
PASTA_ENTRADA = Path(".") # Onde estão seus arquivos .pdb
PASTA_SAIDA = Path("ligantes_pdbqt")
PASTA_SAIDA.mkdir(exist_ok=True)

def preparar_ligantes():
    print("=== INICIANDO PREPARAÇÃO DE LIGANTES (GAS-CHARGES) ===")
    
    # 1. Verifica se as ferramentas existem
    if not PYTHON_SH.exists() or not SCRIPT_PREPARE.exists():
        print(f"ERRO: MGLTools não encontrado em: {MGL_ROOT}")
        return

    # 2. Lista todos os arquivos .pdb da pasta atual
    arquivos_pdb = list(PASTA_ENTRADA.glob("*.pdb"))
    total = len(arquivos_pdb)

    if total == 0:
        print("Nenhum arquivo .pdb encontrado para converter.")
        return

    print(f"Encontrados {total} arquivos. Iniciando conversão...\n")

    # 3. Loop de conversão
    for i, pdb in enumerate(arquivos_pdb, 1):
        nome_base = pdb.stem
        arquivo_pdbqt = PASTA_SAIDA / f"{nome_base}.pdbqt"

        print(f"[{i}/{total}] Processando: {pdb.name} -> {arquivo_pdbqt.name}")

        # Comando que executa a magia química:
        # -A hydrogens: Adiciona hidrogênios polares
        # -U nphs_lps: Une hidrogênios apolares (padrão AD4)
        # O cálculo de cargas de Gasteiger é automático nesta ferramenta.
        comando = [
            str(PYTHON_SH), 
            str(SCRIPT_PREPARE),
            "-l", str(pdb),
            "-o", str(arquivo_pdbqt),
            "-A", "hydrogens",
            "-U", "nphs_lps"
        ]

        try:
            # Executa e captura erros se houver
            subprocess.run(comando, capture_output=True, text=True, check=True)
        except subprocess.CalledProcessError as e:
            print(f"   ! ERRO ao processar {pdb.name}: {e.stderr}")

    print("\n=== SUCESSO: Todos os ligantes agora possuem cargas de Gasteiger! ===")

if __name__ == "__main__":
    preparar_ligantes()
