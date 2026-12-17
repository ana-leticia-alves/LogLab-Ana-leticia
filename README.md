# LogLab - Análise de Logs

**Aluna:** Ana Letícia Alves Bezerra

## Sobre o projeto

O projeto consiste na análise de logs de um sistema de comércio eletrônico. Desenvolvi um dashboard para facilitar a visualização dos dados e identificar possíveis falhas nos serviços.

## Tecnologias utilizadas

- Python
- Streamlit
- DuckDB
- Pandas
- Plotly

## O que foi analisado

- Quantidade de eventos e taxa de erros;
- Picos de tráfego;
- Latência dos serviços (p50, p95 e p99);
- Falhas de autenticação e acesso;
- Transações pelo trace_id;
- Possíveis incidentes;
- Receita por pedido único.

## Resultados

Foram analisados 2 milhões de registros de 7 serviços, com um total de 154.949 erros HTTP, representando 7,75% dos eventos.

Os serviços checkout-service e payment-gateway apresentaram uma quantidade elevada de erros em alguns horários.

## Como executar

Instalar as bibliotecas:

```bash
pip install -r requirements.txt
```

Colocar o arquivo de logs dentro da pasta `dados` e executar:

```bash
python -m streamlit run app.py
```

O arquivo de logs não foi enviado ao GitHub devido ao seu tamanho.

## Conclusão

Com esse trabalho, consegui entender melhor como os logs ajudam a identificar falhas e acompanhar o desempenho de um sistema. O uso do Streamlit facilitou a organização e a visualização dos resultados.