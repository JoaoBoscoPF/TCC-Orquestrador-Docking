import os

def fatiar_sdf(arquivo_entrada, pasta_saida, prefixo):
    
    os.makedirs(pasta_saida, exist_ok=True)

    print(f"Lendo {arquivo_entrada}...")
    with open(arquivo_entrada, 'r') as f:
        conteudo = f.read()

    
    moleculas = conteudo.split('$$$$')
    
    moleculas = [m + '$$$$\n' for m in moleculas if m.strip()]

    print(f"Fatiando {len(moleculas)} moléculas...")

    
    for i, mol in enumerate(moleculas):
        nome_arquivo = os.path.join(pasta_saida, f"{prefixo}_{i+1}.sdf")
        with open(nome_arquivo, 'w') as f:
            f.write(mol)

    print(f"Concluído! {len(moleculas)} arquivos salvos em '{pasta_saida}'.\n")


fatiar_sdf('amostra_actives_50.sdf', 'ligantes_fatiados/ativos', 'ativo')
fatiar_sdf('amostra_decoys_500.sdf', 'ligantes_fatiados/decoys', 'decoy')
