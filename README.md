# Ajudante de Pesca

App que, a partir do sítio, do dia e da previsão, diz que linha, chumbada e isco levar, a melhor hora pela maré e a melhor praia da zona.

- `index.html`: a app inteira, sem dependências para instalar.
- `recolha.py`: recolhe ondas, marés (Open-Meteo) e vento (NOAA GFS) para os 46 sítios e escreve `previsao.json`.
- Windguru: com `--windguru`, `recolha.py` usa a API do Windguru em 8 sítios (Caparica e Trafaria, Sesimbra e Meco). Precisa de uma chave do plano Personal, guardada nos segredos de rede do ambiente do Claude e nunca no código. As regras do Windguru não permitem redistribuir os dados, por isso só se usa com a página da app privada.
- `testes/`: testes com Playwright. As imagens ficam em `testes/saida/`.

`previsao.json` não está no repositório porque muda todos os dias e cobre só 10 dias. Para o criar:

```
pip install eccodes numpy
python3 recolha.py previsao.json
```

Serve a pasta por HTTP (por exemplo `python3 -m http.server`) para a app ler esse ficheiro. Os testes também precisam dele:

```
node testes/condicoes.js
node testes/melhor-praia.js
node testes/desenhos.js
```

A lista de sítios existe em `index.html` (`ZONES`) e em `recolha.py` (`SITES`): se mudares uma, muda a outra.

A app no Claude tem uma cópia de `recolha.py` com o nome `recolha.txt`, que serve para renovar a previsão. Uma tarefa diária faz isso todas as manhãs. Alterações aqui não chegam lá sozinhas.
