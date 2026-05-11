# utils/csv_handler.py - Lógica de salvar e deduplicar CSV
import pandas as pd
import os

def salvar_vagas(vagas: list, arquivo: str):
    if not vagas:
        print("Nenhuma vaga para salvar.")
        return

    df_novo = pd.DataFrame(vagas)

    # Se o arquivo já existe, carrega e deduplica
    if os.path.exists(arquivo):
        df_existente = pd.read_csv(arquivo)
        df_combinado = pd.concat([df_existente, df_novo], ignore_index=True)
        df_combinado.drop_duplicates(subset=["titulo", "empresa", "link"], inplace=True)
    else:
        df_combinado = df_novo

    df_combinado.to_csv(arquivo, index=False, encoding="utf-8-sig")
    print(f"💾 {len(df_combinado)} vagas salvas em '{arquivo}'.")
