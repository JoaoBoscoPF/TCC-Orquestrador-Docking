import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from sklearn.metrics import roc_curve, auc

def extrair_nota_ad4(nome_base):
    caminho_dlg = Path(f"dlg/{nome_base}.dlg") 
    if not caminho_dlg.exists(): return None
    notas = []
    try:
        with open(caminho_dlg, 'r') as f:
            for linha in f:
                if "Estimated Free Energy of Binding" in linha:
                    try:
                        nota = float(linha.split('=')[1].split('kcal/mol')[0].strip())
                        notas.append(nota)
                    except Exception:
                        continue
    except Exception: return None
    if notas: return min(notas)
    return None

def extrair_melhor_pose(caminho_log):
    if not caminho_log.exists(): return None
    with open(caminho_log, 'r') as f: linhas = f.readlines()
    for linha in linhas:
        partes = linha.split()
        if len(partes) == 4 and partes[0] == '1':
            try:
                return float(partes[1]), float(partes[2]), float(partes[3])
            except ValueError:
                continue
    return None

def processar_pasta(pasta_origem, nome_csv_saida):
    pasta_origem = Path(pasta_origem)
    dados = []
    arquivos_log = list(pasta_origem.rglob("*_log.txt"))
    print(f"\nExtraindo dados de {len(arquivos_log)} arquivos em '{pasta_origem.name}'...")
    
    for caminho_log in arquivos_log:
        nome_arquivo = caminho_log.name
        rotulo = 1 if "ativo" in nome_arquivo.lower() else (0 if "decoy" in nome_arquivo.lower() else -1)
        if rotulo == -1: continue
            
        metricas = extrair_melhor_pose(caminho_log)
        if metricas:
            vina_score, cnn_pose, cnn_affinity = metricas
            cnn_vs = cnn_pose * cnn_affinity
            dados.append({
                "Molecula": nome_arquivo.replace("_log.txt", ""),
                "Rotulo": rotulo,
                "Vina_Score": vina_score,
                "CNN_Pose_Score": cnn_pose,
                "CNN_Affinity": cnn_affinity, 
                "CNN_VS": cnn_vs
            })
            
    df = pd.DataFrame(dados)
    df.to_csv(nome_csv_saida, index=False, float_format='%.4f')
    return df

def calcular_ef1(df, coluna_nota, ascendente=False):
    df_ordenado = df.sort_values(by=coluna_nota, ascending=ascendente)
    corte_1_porcento = max(1, int(len(df) * 0.01))
    top_1_df = df_ordenado.head(corte_1_porcento)
    ativos_no_top_1 = top_1_df['Rotulo'].sum()
    total_ativos = df['Rotulo'].sum()
    if total_ativos == 0: return 0.0
    ef1 = (ativos_no_top_1 / corte_1_porcento) / (total_ativos / len(df))
    return ef1

def normalizar_minmax(serie): 
    return (serie - serie.min()) / (serie.max() - serie.min())

def normalizar_ranqueamento(serie):
    return serie.rank(ascending=True) / len(serie)

def plotar_curva_roc(df, titulo, nome_arquivo_saida):
    df['Nota_AD4'] = df['Molecula'].apply(extrair_nota_ad4)
    df = df.dropna(subset=['Nota_AD4']).copy()
    rotulos_reais = df['Rotulo']
    
    def obter_metricas_roc(scores, inverter_sinal=False):
        pontuacoes_finais = -scores if inverter_sinal else scores
        fpr, tpr, _ = roc_curve(rotulos_reais, pontuacoes_finais)
        return fpr, tpr, auc(fpr, tpr)

    fpr_ad4, tpr_ad4, auc_ad4 = obter_metricas_roc(df['Nota_AD4'], inverter_sinal=True)
    fpr_vina, tpr_vina, auc_vina = obter_metricas_roc(df['Vina_Score'], inverter_sinal=True)
    fpr_pose, tpr_pose, auc_pose = obter_metricas_roc(df['CNN_Pose_Score'])
    fpr_afinidade, tpr_afinidade, auc_afinidade = obter_metricas_roc(df['CNN_Affinity'])
    fpr_cnn_vs, tpr_cnn_vs, auc_cnn_vs = obter_metricas_roc(df['CNN_VS'])
    
    ef1_ad4 = calcular_ef1(df, 'Nota_AD4', ascendente=True)
    ef1_vina = calcular_ef1(df, 'Vina_Score', ascendente=True)
    ef1_pose = calcular_ef1(df, 'CNN_Pose_Score', ascendente=False)
    ef1_afinidade = calcular_ef1(df, 'CNN_Affinity', ascendente=False)
    ef1_cnn_vs = calcular_ef1(df, 'CNN_VS', ascendente=False)

    # Prepara os valores ajustados (onde MAIOR = MELHOR para a normalização)
    valores_vina = -df['Vina_Score']
    valores_ad4 = -df['Nota_AD4']
    valores_pose = df['CNN_Pose_Score']
    valores_afinidade = df['CNN_Affinity']
    valores_cnn_vs = df['CNN_VS']

    vina_minmax = normalizar_minmax(valores_vina)
    ad4_minmax = normalizar_minmax(valores_ad4)
    pose_minmax = normalizar_minmax(valores_pose)
    afinidade_minmax = normalizar_minmax(valores_afinidade)
    cnn_vs_minmax = normalizar_minmax(valores_cnn_vs)

    vina_rank = normalizar_ranqueamento(valores_vina)
    ad4_rank = normalizar_ranqueamento(valores_ad4)
    pose_rank = normalizar_ranqueamento(valores_pose)
    afinidade_rank = normalizar_ranqueamento(valores_afinidade)
    cnn_vs_rank = normalizar_ranqueamento(valores_cnn_vs)

    def calcular_consenso(nome_coluna, nota1_minmax, nota1_rank, auc1, nota2_minmax, nota2_rank, auc2):
        soma_pesos = auc1 + auc2
        peso1 = auc1 / soma_pesos
        peso2 = auc2 / soma_pesos
        
        coluna_minmax = f'{nome_coluna}_MinMax'
        coluna_rank = f'{nome_coluna}_Ranqueado'
        
        df[coluna_minmax] = (nota1_minmax * peso1) + (nota2_minmax * peso2)
        df[coluna_rank] = (nota1_rank * peso1) + (nota2_rank * peso2)

        _, _, auc_minmax = obter_metricas_roc(df[coluna_minmax])
        ef1_minmax = calcular_ef1(df, coluna_minmax, ascendente=False)
        
        _, _, auc_rank = obter_metricas_roc(df[coluna_rank])
        ef1_rank = calcular_ef1(df, coluna_rank, ascendente=False)
        
        return auc_minmax, ef1_minmax, auc_rank, ef1_rank

    auc_vina_pose_mm, ef1_vina_pose_mm, auc_vina_pose_rk, ef1_vina_pose_rk = calcular_consenso('Consenso_Vina_Pose', vina_minmax, vina_rank, auc_vina, pose_minmax, pose_rank, auc_pose)
    auc_vina_afinidade_mm, ef1_vina_afinidade_mm, auc_vina_afinidade_rk, ef1_vina_afinidade_rk = calcular_consenso('Consenso_Vina_Afinidade', vina_minmax, vina_rank, auc_vina, afinidade_minmax, afinidade_rank, auc_afinidade)
    auc_vina_cnn_vs_mm, ef1_vina_cnn_vs_mm, auc_vina_cnn_vs_rk, ef1_vina_cnn_vs_rk = calcular_consenso('Consenso_Vina_CNN_VS', vina_minmax, vina_rank, auc_vina, cnn_vs_minmax, cnn_vs_rank, auc_cnn_vs)

    
    auc_ad4_pose_mm, ef1_ad4_pose_mm, auc_ad4_pose_rk, ef1_ad4_pose_rk = calcular_consenso('Consenso_AD4_Pose', ad4_minmax, ad4_rank, auc_ad4, pose_minmax, pose_rank, auc_pose)
    auc_ad4_afinidade_mm, ef1_ad4_afinidade_mm, auc_ad4_afinidade_rk, ef1_ad4_afinidade_rk = calcular_consenso('Consenso_AD4_Afinidade', ad4_minmax, ad4_rank, auc_ad4, afinidade_minmax, afinidade_rank, auc_afinidade)
    auc_ad4_cnn_vs_mm, ef1_ad4_cnn_vs_mm, auc_ad4_cnn_vs_rk, ef1_ad4_cnn_vs_rk = calcular_consenso('Consenso_AD4_CNN_VS', ad4_minmax, ad4_rank, auc_ad4, cnn_vs_minmax, cnn_vs_rank, auc_cnn_vs)


    print(f"\nResultados extraídos para o {titulo}:")
    
    print("\n" + "="*60)
    print(" === SCORES PUROS ===")
    print("-" * 60)
    print(f" -> AutoDock 4            : AUC = {auc_ad4:.4f} | EF1% = {ef1_ad4:.1f}")
    print(f" -> Vina Score            : AUC = {auc_vina:.4f} | EF1% = {ef1_vina:.1f}")
    print(f" -> CNN Pose              : AUC = {auc_pose:.4f} | EF1% = {ef1_pose:.1f}")
    print(f" -> CNN Affinity          : AUC = {auc_afinidade:.4f} | EF1% = {ef1_afinidade:.1f}")
    print(f" -> CNN_VS                : AUC = {auc_cnn_vs:.4f} | EF1% = {ef1_cnn_vs:.1f}")
    
    print("\n" + "="*60)
    print(" === CONSENSOS COM VINA ===")
    print("-" * 60)
    print(f" -> Vina + Pose (MinMax)       : AUC = {auc_vina_pose_mm:.4f} | EF1% = {ef1_vina_pose_mm:.1f}")
    print(f" -> Vina + Pose (Rank)         : AUC = {auc_vina_pose_rk:.4f} | EF1% = {ef1_vina_pose_rk:.1f}")
    print(" ............................................................")
    print(f" -> Vina + Affinity (MinMax)   : AUC = {auc_vina_afinidade_mm:.4f} | EF1% = {ef1_vina_afinidade_mm:.1f}")
    print(f" -> Vina + Affinity (Rank)     : AUC = {auc_vina_afinidade_rk:.4f} | EF1% = {ef1_vina_afinidade_rk:.1f}")
    print(" ............................................................")
    print(f" -> Vina + CNN_VS (MinMax)     : AUC = {auc_vina_cnn_vs_mm:.4f} | EF1% = {ef1_vina_cnn_vs_mm:.1f}")
    print(f" -> Vina + CNN_VS (Rank)       : AUC = {auc_vina_cnn_vs_rk:.4f} | EF1% = {ef1_vina_cnn_vs_rk:.1f}")
    
    print("\n" + "="*60)
    print(" === CONSENSOS COM AD4 ===")
    print("-" * 60)
    print(f" -> AD4 + Pose (MinMax)        : AUC = {auc_ad4_pose_mm:.4f} | EF1% = {ef1_ad4_pose_mm:.1f}")
    print(f" -> AD4 + Pose (Rank)          : AUC = {auc_ad4_pose_rk:.4f} | EF1% = {ef1_ad4_pose_rk:.1f}")
    print(" ............................................................")
    print(f" -> AD4 + Affinity (MinMax)    : AUC = {auc_ad4_afinidade_mm:.4f} | EF1% = {ef1_ad4_afinidade_mm:.1f}")
    print(f" -> AD4 + Affinity (Rank)      : AUC = {auc_ad4_afinidade_rk:.4f} | EF1% = {ef1_ad4_afinidade_rk:.1f}")
    print(" ............................................................")
    print(f" -> AD4 + CNN_VS (MinMax)      : AUC = {auc_ad4_cnn_vs_mm:.4f} | EF1% = {ef1_ad4_cnn_vs_mm:.1f}")
    print(f" -> AD4 + CNN_VS (Rank)        : AUC = {auc_ad4_cnn_vs_rk:.4f} | EF1% = {ef1_ad4_cnn_vs_rk:.1f}")
    
    plt.figure(figsize=(12, 9))
    
    plt.plot([0, 1], [0, 1], color='black', linestyle=':', alpha=0.6)
    
    plt.plot(fpr_ad4, tpr_ad4, label=f'AutoDock 4 (AUC = {auc_ad4:.3f} | EF1% = {ef1_ad4:.1f})', color='blue',  linewidth=2)
    plt.plot(fpr_vina, tpr_vina, label=f'Vina Score (AUC = {auc_vina:.3f} | EF1% = {ef1_vina:.1f})', color='gray',  linewidth=2)
    plt.plot(fpr_pose, tpr_pose, label=f'CNN Pose (AUC = {auc_pose:.3f} | EF1% = {ef1_pose:.1f})', color='purple',  linewidth=2)
    plt.plot(fpr_afinidade, tpr_afinidade, label=f'CNN Affinity (AUC = {auc_afinidade:.3f} | EF1% = {ef1_afinidade:.1f})', color='cyan', linewidth=2)
    plt.plot(fpr_cnn_vs, tpr_cnn_vs, label=f'CNN_VS (AUC = {auc_cnn_vs:.3f} | EF1% = {ef1_cnn_vs:.1f})', color='orange',  linewidth=2)
    
    fpr_campeao, tpr_campeao, _ = obter_metricas_roc(df['Consenso_Vina_CNN_VS_Ranqueado'])
    plt.plot(fpr_campeao, tpr_campeao, label=f'Consenso Vina + CNN_VS [Rank] (AUC = {auc_vina_cnn_vs_rk:.3f} | EF1% = {ef1_vina_cnn_vs_rk:.1f})', color='red', linewidth=2.5)
    
    plt.title(f'Desempenho de Triagem Virtual (Curva ROC)\n{titulo}', fontsize=14, fontweight='bold', pad=15)
    plt.xlabel('Taxa de Falsos Positivos (FPR)', fontsize=12)
    plt.ylabel('Taxa de Verdadeiros Positivos (TPR)', fontsize=12)
    plt.legend(loc="lower right", fontsize=11, framealpha=0.9, edgecolor='black')
    plt.grid(alpha=0.4, linestyle='--')
    plt.xlim([-0.02, 1.02])
    plt.ylim([-0.02, 1.02])
    
    plt.savefig(nome_arquivo_saida, dpi=300, bbox_inches='tight')
    plt.close()

if __name__ == "__main__":
    BASE_DIR = Path(__file__).parent.absolute()
    pasta_padrao = BASE_DIR / "resultados_gnina" 
    
    print("=== INICIANDO PIPELINE DE ANÁLISE (CIÊNCIA DE DADOS) ===")
    dataframe_resultados = processar_pasta(pasta_padrao, "metricas_padrao.csv")
    if not dataframe_resultados.empty: 
        plotar_curva_roc(dataframe_resultados, "Alvo Proteico - Protocolo Padrão", "roc_final.png")
    print("=== ANÁLISE CONCLUÍDA! VERIFIQUE 'roc_final.png' ===")