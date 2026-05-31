import subprocess
import time
import shutil
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

# Configurações de Pastas e Processamento
PASTA_DPF = Path("dpf")
PASTA_DLG = Path("dlg")
PASTA_LIGANTES = Path("ligantes_pdbqt") # A pasta onde os arquivos reais estão
NUM_WORKERS = 8 # Seus 8 núcleos

# Cria a pasta de saída se não existir
PASTA_DLG.mkdir(exist_ok=True)

def executar_ad4(arquivo_dpf):
    """Função isolada que traz a molécula, roda o AD4 e limpa a sujeira."""
    nome_base = arquivo_dpf.stem
    arquivo_dlg = PASTA_DLG / f"{nome_base}.dlg"
    
    # Caminhos para o truque de movimentação
    ligante_origem = PASTA_LIGANTES / f"{nome_base}.pdbqt"
    ligante_temp = Path(f"{nome_base}.pdbqt") # Na raiz
    
    # 1. Copia o ligante temporariamente para a raiz (onde o AD4 está olhando)
    if ligante_origem.exists():
        shutil.copy(ligante_origem, ligante_temp)
        
    comando = ["autodock4", "-p", str(arquivo_dpf), "-l", str(arquivo_dlg)]
    
    try:
        subprocess.run(comando, capture_output=True, text=True, check=True)
        sucesso = True
    except subprocess.CalledProcessError:
        sucesso = False
        
    # 2. Limpa a sujeira imediatamente após rodar (mantém a pasta limpa!)
    if ligante_temp.exists():
        ligante_temp.unlink()
        
    return sucesso

if __name__ == "__main__":
    print("=== INICIANDO PIPELINE AUTODOCK 4 (AD4) ===")
    
    arquivos_dpf = list(PASTA_DPF.glob("*.dpf"))
    total_moleculas = len(arquivos_dpf)
    
    if total_moleculas == 0:
        print("ERRO: Nenhum arquivo .dpf encontrado na pasta 'dpf/'.")
        exit()

    print(f"Processos Simultâneos: {NUM_WORKERS} | Processando {total_moleculas} moléculas")
    
    
    tempo_inicio = time.time()

    with ProcessPoolExecutor(max_workers=NUM_WORKERS) as executor:
        resultados = list(executor.map(executar_ad4, arquivos_dpf))
        
    sucessos = resultados.count(True)
    falhas = resultados.count(False)

    tempo_fim = time.time()
    tempo_total = tempo_fim - tempo_inicio
    
    horas = int(tempo_total // 3600)
    minutos = int((tempo_total % 3600) // 60)
    segundos = int(tempo_total % 60)

    print("\n--- RESUMO DO PROCESSAMENTO AD4 ---")
    print(f"Sucessos: {sucessos} | Falhas: {falhas}")
    print(f"=== CONCLUÍDO EM {horas}h {minutos}m {segundos}s ===")
