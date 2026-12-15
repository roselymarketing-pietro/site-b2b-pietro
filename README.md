# site-b2b-pietro

Compressão de imagens para o site de atacado da Pietro Moda Fitness (Pietro B2B, Nuvemshop).

## Regras

- Saída sempre em **JPG**.
- Cada arquivo com no máximo **200 KB**.
- **Dimensões em pixels nunca mudam.**
- Leve ajuste de nitidez antes da compressão.
- Metadados (EXIF) removidos; a orientação da foto é aplicada antes.
- Os arquivos originais nunca são alterados.

## Uso

```bash
pip install pillow
python compress.py PASTA_ENTRADA PASTA_SAIDA
```

Opções:

- `--max-kb 200` altera o limite de tamanho.
- `--sem-nitidez` desliga o ajuste de nitidez.

Ao final, o script mostra um resumo e lista as imagens que não couberam no limite mesmo na qualidade mínima. Essas imagens só têm as dimensões reduzidas com autorização.

## Cuidados (repositório)

- Não subir fotos originais nem fotos de lançamentos antes de irem ao ar.
- Não subir senhas, tokens nem links do Drive.
- Não subir dados de clientes ou pedidos.
