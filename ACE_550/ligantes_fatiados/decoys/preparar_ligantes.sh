#!/bin/bash

# 1. Configuração dos caminhos do MGLTools (Ajuste para a sua pasta real)
MGL_ROOT="/home/bosco/Downloads/mgltools_x86_64Linux2_1.5.7"
PYTHON_SH="$MGL_ROOT/bin/pythonsh"
SCRIPT_PREPARE="$MGL_ROOT/MGLToolsPckgs/AutoDockTools/Utilities24/prepare_ligand4.py"

echo "=== Iniciando a conversão de SDF para PDBQT ==="

# 2. Loop passando por todos os arquivos .sdf da pasta
for arquivo_sdf in *.sdf; do
    
    # Pega o nome do arquivo sem a extensão (ex: de "ligante1.sdf" vira "ligante1")
    nome_base="${arquivo_sdf%.sdf}"
    
    echo "Processando: $nome_base"

    # ETAPA A: Open Babel converte SDF para PDB
    obabel "$arquivo_sdf" -O "${nome_base}.pdb" 2>/dev/null

    # ETAPA B: MGLTools converte PDB para PDBQT com Gasteiger e Hidrogênios
    "$PYTHON_SH" "$SCRIPT_PREPARE" -l "${nome_base}.pdb" -A hydrogens -o "${nome_base}.pdbqt"

    # ETAPA C: Limpeza (Apaga o .pdb temporário para não poluir sua pasta)
    rm "${nome_base}.pdb"

done

echo "=== Preparação concluída com sucesso! ==="
