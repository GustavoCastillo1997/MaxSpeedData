import pandas as pd
import os


worksheet = 'C:\\Users\\GUSTAVO\\Documents\\vel_1.xlsx'
final_directory = 'C:\\Users\\GUSTAVO\\Documents\\Split Files'

df = pd.read_excel(worksheet)
lane_count = len(df)

batch_size = 10_000
for i in range(11):
    if i == 11:
        start = i * batch_size
        end = lane_count - start
        df_batch = df.iloc[start:end]
        file_name = os.path.join(final_directory, f'vel_{i + 1}.xlsx')
        df_batch.to_excel(file_name, index=False)
        print(f"Salvo: {file_name} ({start} a {lane_count - start})")
    else:
        start = i * batch_size
        end = (i + 1) * batch_size
        df_batch = df.iloc[start:end]
        file_name = os.path.join(final_directory, f'vel_{i+1}.xlsx')
        df_batch.to_excel(file_name, index=False)
        print(f"Salvo: {file_name} ({start} a {end})")

print(f'Total de linhas: {lane_count}')
