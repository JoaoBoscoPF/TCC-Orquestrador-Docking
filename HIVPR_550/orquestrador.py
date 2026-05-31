import os
import time
import subprocess
import concurrent.futures
from pathlib import Path


PROCESSOS = 8 

BASE_DIR = Path(__file__).parent.absolute()
CAMINHO_GNINA = (BASE_DIR / "../../../bin/gnina").resolve()

RECEPTOR = (BASE_DIR / "receptor_limpo.pdbqt").resolve()
CRISTAL = (BASE_DIR / "crystal_ligand.mol2").resolve()

PASTA_LIGANTES = (BASE_DIR / "ligantes_fatiados").resolve()
PASTA_RESULTADOS = (BASE_DIR / "resultados_gnina")
os.makedirs(PASTA_RESULTADOS, exist_ok=True)

def limpar_arquivo(caminho):
    if caminho.exists():
        with open(caminho, 'rb') as f:
            content = f.read()
            
        clean_content = content.replace(b'\r\n', b'\n')
        clean_content = clean_content.lstrip(b'\n')
        
        with open(caminho, 'wb') as f:
            f.write(clean_content)

def executar_docking(caminho_ligante):
    caminho_ligante = Path(caminho_ligante).resolve()
    limpar_arquivo(caminho_ligante)
    
    nome_base = caminho_ligante.stem
    saida_sdf = PASTA_RESULTADOS / f"{nome_base}_docked.sdf"
    saida_log = PASTA_RESULTADOS / f"{nome_base}_log.txt"
    
    comando = [
        str(CAMINHO_GNINA),
        "--receptor", str(RECEPTOR),
        "--ligand", str(caminho_ligante),
        "--out", str(saida_sdf),
        "--log", str(saida_log),
        "--center_x", "20.816",
        "--center_y", "0.995",
        "--center_z", "12.621",
        "--size_x", "20.25",
        "--size_y", "20.25",
        "--size_z", "20.25",
        "--exhaustiveness", "8",
        "--num_modes", "9",
        "--cnn_scoring", "rescore",
        "--cnn", "crossdock_default2018",
        "--cpu", "1",
        "--seed", "42"
    ]
    
    inicio_proc = time.time()
    processo = subprocess.run(comando, capture_output=True, text=True)
    tempo_exec = time.time() - inicio_proc
    
   
    if saida_sdf.exists() and saida_sdf.stat().st_size > 500:
        return f"SUCESSO: {nome_base} | Tempo: {tempo_exec:.1f}s"
    else:
        with open(saida_log, "a") as f:
            f.write("\n--- ERRO DO SISTEMA ---\n")
            f.write(processo.stderr)
        return f"FALHA: {nome_base} | Verifique o log"

if __name__ == "__main__":
    print(f"=== INICIANDO PIPELINE DE TRIAGEM VIRTUAL (DUD-E) ===")
    
    limpar_arquivo(RECEPTOR)
    limpar_arquivo(CRISTAL)
    
    arquivos_todos = sorted(list(PASTA_LIGANTES.rglob("*.sdf")))
    arquivos = arquivos_todos
    
    if not arquivos:
        print("Erro: Nenhum ligante encontrado em 'ligantes_fatiados'.")
        exit()

    print(f"Processos Simultâneos: {PROCESSOS} | Processando {len(arquivos)} moléculas com o GNINA Padrão")
    
    inicio = time.time()
    with concurrent.futures.ProcessPoolExecutor(max_workers=PROCESSOS) as executor:
        resultados = list(executor.map(executar_docking, arquivos))
    
  
    sucessos = sum(1 for res in resultados if "SUCESSO" in res)
    falhas = len(resultados) - sucessos

    print("\n--- RESUMO DO PROCESSAMENTO ---")
    print(f"Moléculas processadas: {len(resultados)}")
    print(f"Sucessos: {sucessos}")
    print(f"Falhas: {falhas}")

    if falhas > 0:
        print("\nDetalhes das Falhas:")
        for res in resultados:
            if "FALHA" in res:
                print(res)
                
    tempo_total = int(time.time() - inicio)
    horas, resto = divmod(tempo_total, 3600)
    minutos, segundos = divmod(resto, 60)
    
    print(f"\n=== CONCLUÍDO EM {horas} HORAS, {minutos} MINUTOS E {segundos} SEGUNDOS ===")
