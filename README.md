# site-b2b-pietro

Compressão de imagens para o site de atacado da Pietro Moda Fitness (Pietro B2B, Nuvemshop).

## Regras

- Saída sempre em **JPG**.
- Cada arquivo com no máximo **200 KB**.
- **Largura máxima de 1080 px**, mantendo a proporção (autorizado em 15/12/2026; a Nuvemshop recomenda 1024 x 1024 px). Fotos menores não são ampliadas.
- Leve ajuste de nitidez depois do redimensionamento.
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
- `--largura-max 0` mantém as dimensões originais.

Para as fotos do site da Convertr, use a automação **Fotos B2B** (aba Actions), que roda o `processar.py` por lotes.

Ao final, o script mostra um resumo e lista as imagens que não couberam no limite mesmo na qualidade mínima. Essas imagens precisam de revisão.

## Cuidados (repositório)

- Não subir fotos originais nem fotos de lançamentos antes de irem ao ar.
- Não subir senhas, tokens nem links do Drive.
- Não subir dados de clientes ou pedidos.
