import subprocess
from pathlib import Path

# Caminho exato onde acabamos de instalar o MGLTools
MGL_ROOT = Path("/home/bosco/Downloads/mgltools_x86_64Linux2_1.5.7") 

# Montando os caminhos das ferramentas
PYTHON_SH = MGL_ROOT / "bin" / "pythonsh"
SCRIPT_DPF = MGL_ROOT / "MGLToolsPckgs" / "AutoDockTools" / "Utilities24" / "prepare_dpf4.py"

# Pastas e Arquivos do projeto
PASTA_LIGANTES = Path("ligantes_pdbqt")
RECEPTOR = Path("receptor_limpo.pdbqt")
PASTA_DPF = Path("dpf")

# Cria a pasta DPF se não existir
PASTA_DPF.mkdir(exist_ok=True)

if __name__ == "__main__":
    print("=== INICIANDO GERAÇÃO DE ARQUIVOS DPF (AUTODOCK 4) ===")
    
    if not PYTHON_SH.exists() or not SCRIPT_DPF.exists():
        print("ERRO: MGLTools não encontrado no caminho especificado.")
        exit()

    ligantes = list(PASTA_LIGANTES.glob("*.pdbqt"))
    total = len(ligantes)
    print(f"Encontrados {total} ligantes para processar. Receptor: {RECEPTOR.name}\n")

    for i, ligante in enumerate(ligantes, 1):
        nome_base = ligante.stem
        arquivo_saida = PASTA_DPF / f"{nome_base}.dpf"
        
        print(f"[{i}/{total}] Gerando DPF para: {nome_base}...", end=" ", flush=True)
        
        comando = [
            str(PYTHON_SH), str(SCRIPT_DPF),
            "-l", str(ligante),
            "-r", str(RECEPTOR),
            "-o", str(arquivo_saida),
            "-p", "ga_run=10",
            "-p", "ga_num_evals=2500000",
            "-p", "ga_pop_size=150"
        ]
        
        try:
            subprocess.run(comando, capture_output=True, text=True, check=True)
            print("OK!")
        except subprocess.CalledProcessError as e:
            print(f"ERRO!\n{e.stderr}")

    print("\n=== GERAÇÃO DE DPFs CONCLUÍDA! ===")
