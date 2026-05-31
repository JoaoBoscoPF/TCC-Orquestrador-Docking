import random

def realizar_amostragem(input_path, output_path, quantidade, seed=42, remover_enxofre=False):
    random.seed(seed)
    
    try:
        with open(input_path, 'r', encoding='utf-8', errors='ignore') as f:
            conteudo = f.read()
        
        blocos_crus = conteudo.split('$$$$')
        
        moleculas = []
        for m in blocos_crus:
            m_limpo = m.strip() 
            
            if m_limpo: 
                if remover_enxofre and ' S ' in m_limpo:
                    continue
                moleculas.append(m_limpo + '\n$$$$\n')
        
        total_disponivel = len(moleculas)
        
        if total_disponivel < quantidade:
            print(f"Aviso: {input_path} possui apenas {total_disponivel} moléculas válidas. Extraindo todas.")
            amostra = moleculas
        else:
            amostra = random.sample(moleculas, quantidade)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.writelines(amostra)
            
        print(f"Sucesso: {len(amostra)} moléculas salvas em '{output_path}'.")
        
    except FileNotFoundError:
        print(f"Erro: O arquivo '{input_path}' não foi encontrado. Certifique-se de descompactar o .gz primeiro.")

if __name__ == "__main__":
    
    print("Processando Ativos...")
    realizar_amostragem('actives_final.sdf', 'amostra_actives_50.sdf', 50, remover_enxofre=True)
    print("\nProcessando Decoys...")
    realizar_amostragem('decoys_final.sdf', 'amostra_decoys_500.sdf', 500)