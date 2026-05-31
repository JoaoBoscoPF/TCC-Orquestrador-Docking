#!/bin/bash


MGL_ROOT="/home/bosco/Downloads/mgltools_x86_64Linux2_1.5.7"
PYTHON_SH="$MGL_ROOT/bin/pythonsh"
SCRIPT_PREPARE="$MGL_ROOT/MGLToolsPckgs/AutoDockTools/Utilities24/prepare_ligand4.py"

echo "=== Iniciando a conversão de SDF para PDBQT ==="


for arquivo_sdf in *.sdf; do
    
   
    nome_base="${arquivo_sdf%.sdf}"
    
    echo "Processando: $nome_base"

    
    obabel "$arquivo_sdf" -O "${nome_base}.pdb" 2>/dev/null

    
    "$PYTHON_SH" "$SCRIPT_PREPARE" -l "${nome_base}.pdb" -A hydrogens -o "${nome_base}.pdbqt"

    
    rm "${nome_base}.pdb"

done

echo "=== Preparação concluída com sucesso! ==="
