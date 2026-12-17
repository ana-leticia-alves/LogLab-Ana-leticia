import streamlit as st
import duckdb
import plotly.express as px

st.set_page_config(
    page_title="LogLab - Ana Letícia",
    layout="wide"
)

st.title("LogLab - Análise de Logs")
st.caption("Ana Letícia Alves Bezerra ")

arquivo = "dados/ecommerce_ds_05e9a3a3c809.jsonl"

@st.cache_data
def consultar(sql, parametros=()):
    with duckdb.connect() as con:
        con.execute("SET TimeZone = 'America/Fortaleza'")

        con.execute(f"""
            CREATE VIEW logs AS
            SELECT * FROM read_json_auto(
                '{arquivo}',
                format='newline_delimited'
            )
        """)

        return con.execute(sql, parametros).df()


def moeda(valor):
    if valor is None or valor != valor:
        return "R$ 0,00"

    return "R$ " + f"{valor:,.2f}".replace(
        ",", "X"
    ).replace(".", ",").replace("X", ".")


resumo = consultar("""
    SELECT
        COUNT(*) AS total,
        COUNT(*) FILTER (WHERE status >= 400) AS erros,
        COUNT(DISTINCT service) AS servicos
    FROM logs
""")

total = int(resumo["total"][0])
erros = int(resumo["erros"][0])
servicos_total = int(resumo["servicos"][0])
taxa = erros / total * 100 if total else 0

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total de eventos", f"{total:,}".replace(",", "."))
c2.metric("Erros HTTP", f"{erros:,}".replace(",", "."))
c3.metric("Taxa de erros", f"{taxa:.2f}%")
c4.metric("Serviços", servicos_total)

st.divider()

st.sidebar.title("LogLab")

pagina = st.sidebar.radio(
    "Menu de análise",
    [
        "Tráfego e erros",
        "Latência por serviço",
        "Transações e segurança",
        "Resultados da análise"
    ]
)

if pagina == "Tráfego e erros":

    st.header("1. Tráfego e erros")

    servicos = consultar("""
        SELECT
            service,
            COUNT(*) AS quantidade,
            COUNT(*) FILTER (WHERE status >= 400) AS erros,
            ROUND(
                100.0 * COUNT(*) FILTER (WHERE status >= 400)
                / COUNT(*), 2
            ) AS taxa_erro
        FROM logs
        GROUP BY service
        ORDER BY quantidade DESC
    """)

    fig = px.bar(
        servicos,
        x="service",
        y="quantidade",
        color="service",
        title="Eventos por serviço",
        labels={
            "service": "Serviço",
            "quantidade": "Quantidade de eventos"
        }
    )

    st.plotly_chart(fig)

    st.subheader("Erros por serviço")
    st.dataframe(servicos)

    fig = px.bar(
        servicos,
        x="service",
        y="taxa_erro",
        color="service",
        title="Taxa de erros por serviço",
        labels={
            "service": "Serviço",
            "taxa_erro": "Taxa de erros (%)"
        }
    )

    st.plotly_chart(fig)

    status = consultar("""
        SELECT status, COUNT(*) AS quantidade
        FROM logs
        GROUP BY status
        ORDER BY status
    """)

    fig = px.pie(
        status,
        names="status",
        values="quantidade",
        title="Distribuição dos status HTTP"
    )

    st.plotly_chart(fig)
    st.dataframe(status)

    trafego = consultar("""
        SELECT
            date_trunc('hour', timestamp) AS horario,
            COUNT(*) AS eventos,
            COUNT(*) FILTER (WHERE status >= 400) AS erros,
            ROUND(
                100.0 * COUNT(*) FILTER (WHERE status >= 400)
                / COUNT(*), 2
            ) AS taxa_erro
        FROM logs
        GROUP BY horario
        ORDER BY horario
    """)

    fig = px.line(
        trafego,
        x="horario",
        y=["eventos", "erros"],
        title="Tráfego e erros por hora"
    )

    st.plotly_chart(fig)

    st.subheader("Maiores picos de tráfego")
    st.dataframe(trafego.nlargest(10, "eventos"))

    fig = px.line(
        trafego,
        x="horario",
        y="taxa_erro",
        title="Taxa de erros por horário"
    )

    st.plotly_chart(fig)


elif pagina == "Latência por serviço":

    st.header("2. Latência por serviço")

    latencia = consultar("""
        SELECT
            service,
            ROUND(AVG(duration_ms), 2) AS media,
            ROUND(quantile_cont(duration_ms, 0.50), 2) AS p50,
            ROUND(quantile_cont(duration_ms, 0.95), 2) AS p95,
            ROUND(quantile_cont(duration_ms, 0.99), 2) AS p99
        FROM logs
        WHERE duration_ms IS NOT NULL
        GROUP BY service
        ORDER BY p95 DESC
    """)

    st.dataframe(latencia)

    fig = px.bar(
        latencia,
        x="service",
        y=["p50", "p95", "p99"],
        barmode="group",
        title="Comparação da latência dos serviços",
        labels={
            "service": "Serviço",
            "value": "Tempo (ms)"
        }
    )

    st.plotly_chart(fig)

    st.caption(
        "Os percentis p50, p95 e p99 mostram o tempo "
        "em que 50%, 95% e 99% dos eventos foram concluídos."
    )

    horarios = consultar("""
        SELECT
            date_trunc('hour', timestamp) AS horario,
            service,
            ROUND(quantile_cont(duration_ms, 0.95), 2) AS p95
        FROM logs
        WHERE duration_ms IS NOT NULL
        GROUP BY horario, service
        ORDER BY horario
    """)

    fig = px.line(
        horarios,
        x="horario",
        y="p95",
        color="service",
        title="Latência por horário",
        labels={
            "horario": "Horário",
            "p95": "Latência (ms)",
            "service": "Serviço"
        }
    )

    st.plotly_chart(fig)

    st.subheader("Horários com maior latência")
    st.dataframe(horarios.nlargest(20, "p95"))


elif pagina == "Transações e segurança":

    st.header("3. Transações e segurança")

    ips = consultar("""
        SELECT client_ip, COUNT(*) AS falhas
        FROM logs
        WHERE status IN (401, 403)
        GROUP BY client_ip
        ORDER BY falhas DESC
        LIMIT 20
    """)

    st.subheader("IPs com mais falhas de acesso")
    st.dataframe(ips)

    fig = px.bar(
        ips,
        x="client_ip",
        y="falhas",
        title="Falhas de acesso por IP"
    )

    st.plotly_chart(fig)

    falhas = consultar("""
        SELECT
            date_trunc('hour', timestamp) AS horario,
            client_ip,
            route,
            status,
            COUNT(*) AS quantidade
        FROM logs
        WHERE status IN (401, 403)
        GROUP BY horario, client_ip, route, status
        ORDER BY quantidade DESC
        LIMIT 30
    """)

    st.subheader("Falhas de autenticação e acesso")
    st.dataframe(falhas)

    st.caption(
        "A repetição dessas falhas pode indicar um problema "
        "de segurança, mas não confirma um ataque."
    )

    rotas = consultar("""
        SELECT route, status, COUNT(*) AS quantidade
        FROM logs
        WHERE status >= 400
        GROUP BY route, status
        ORDER BY quantidade DESC
        LIMIT 20
    """)

    st.subheader("Rotas com mais erros")
    st.dataframe(rotas)

    fig = px.bar(
        rotas,
        x="route",
        y="quantidade",
        color=rotas["status"].astype(str),
        title="Erros por rota"
    )

    st.plotly_chart(fig)

    st.divider()

    st.subheader("Busca de transações")

    exemplos = consultar("""
        SELECT DISTINCT trace_id
        FROM logs
        WHERE event = 'purchase_completed'
            AND trace_id IS NOT NULL
        LIMIT 10
    """)

    exemplo = st.selectbox(
        "Selecione uma transação",
        exemplos["trace_id"].tolist()
    )

    trace = st.text_input("Ou digite um trace_id")

    if st.button("Buscar"):

        trace_busca = trace.strip() or exemplo

        if trace_busca:

            resultado = consultar("""
                SELECT
                    timestamp,
                    service,
                    event,
                    route,
                    status,
                    duration_ms,
                    trace_id,
                    span_id,
                    parent_span_id
                FROM logs
                WHERE trace_id = ?
                ORDER BY timestamp
            """, (trace_busca,))

            if resultado.empty:
                st.warning("Transação não encontrada.")

            else:
                st.write(f"Eventos encontrados: {len(resultado)}")
                st.dataframe(resultado)

                fig = px.bar(
                    resultado,
                    x="event",
                    y="duration_ms",
                    color="service",
                    title="Tempo de cada etapa da transação"
                )

                st.plotly_chart(fig)


elif pagina == "Resultados da análise":

    st.header("4. Resultados da análise")

    incidentes = consultar("""
        SELECT
            date_trunc('hour', timestamp) AS horario,
            service,
            COUNT(*) AS eventos,
            COUNT(*) FILTER (WHERE status >= 500) AS erros_servidor,
            ROUND(
                100.0 * COUNT(*) FILTER (WHERE status >= 500)
                / COUNT(*), 2
            ) AS taxa_erro
        FROM logs
        GROUP BY horario, service
        HAVING erros_servidor > 0
        ORDER BY erros_servidor DESC
        LIMIT 30
    """)

    st.subheader("Possíveis incidentes")
    st.dataframe(incidentes)

    fig = px.bar(
        incidentes,
        x="horario",
        y="erros_servidor",
        color="service",
        title="Horários com mais erros de servidor"
    )

    st.plotly_chart(fig)

    st.download_button(
        "Baixar dados dos incidentes",
        data=incidentes.to_csv(index=False),
        file_name="incidentes.csv",
        mime="text/csv"
    )

    st.subheader("Evidências dos erros")

    evidencias_erros = consultar("""
        SELECT
            timestamp,
            service,
            route,
            status,
            event,
            trace_id,
            duration_ms
        FROM logs
        WHERE status >= 500
        ORDER BY timestamp
        LIMIT 50
    """)

    st.dataframe(evidencias_erros)

    st.divider()

    compras = consultar("""
        SELECT COUNT(*) AS quantidade
        FROM logs
        WHERE event = 'purchase_completed'
    """)

    st.metric(
        "Eventos de compra concluída",
        f'{int(compras["quantidade"][0]):,}'.replace(",", ".")
    )

    st.subheader("Receita por pedido único")

    receita = consultar("""
        WITH pedidos AS (
            SELECT
                order_id,
                MAX(order_value) AS valor
            FROM logs
            WHERE event = 'purchase_completed'
                AND order_id IS NOT NULL
                AND order_value IS NOT NULL
            GROUP BY order_id
        )
        SELECT
            COUNT(*) AS pedidos_unicos,
            SUM(valor) AS receita_total,
            AVG(valor) AS ticket_medio
        FROM pedidos
    """)

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Pedidos únicos com valor",
        f'{int(receita["pedidos_unicos"][0]):,}'.replace(",", ".")
    )

    c2.metric(
        "Receita total",
        moeda(receita["receita_total"][0])
    )

    c3.metric(
        "Ticket médio",
        moeda(receita["ticket_medio"][0])
    )

    st.caption(
        "Foram consideradas apenas as compras concluídas, "
        "sem repetir o número do pedido."
    )

    duplicidades = consultar("""
        SELECT
            order_id,
            COUNT(*) AS registros,
            COUNT(DISTINCT order_value) AS valores_distintos
        FROM logs
        WHERE event = 'purchase_completed'
            AND order_id IS NOT NULL
        GROUP BY order_id
        HAVING COUNT(*) > 1
    """)

    st.metric("Pedidos com registros repetidos", len(duplicidades))

    divergencias = duplicidades[
        duplicidades["valores_distintos"] > 1
    ]

    if not divergencias.empty:

        st.warning(
            "Alguns pedidos possuem valores diferentes. "
            "Foi considerado o maior valor de cada pedido."
        )

        st.dataframe(divergencias)

    receita_dia = consultar("""
        WITH pedidos AS (
            SELECT
                order_id,
                MIN(timestamp) AS horario,
                MAX(order_value) AS valor
            FROM logs
            WHERE event = 'purchase_completed'
                AND order_id IS NOT NULL
                AND order_value IS NOT NULL
            GROUP BY order_id
        )
        SELECT
            CAST(horario AS DATE) AS dia,
            COUNT(*) AS pedidos,
            ROUND(SUM(valor), 2) AS receita
        FROM pedidos
        GROUP BY dia
        ORDER BY dia
    """)

    st.subheader("Receita por dia")

    fig = px.bar(
        receita_dia,
        x="dia",
        y="receita",
        title="Receita diária",
        labels={
            "dia": "Data",
            "receita": "Receita"
        }
    )

    st.plotly_chart(fig)
    st.dataframe(receita_dia)

    st.download_button(
        "Baixar dados da receita",
        data=receita_dia.to_csv(index=False),
        file_name="receita.csv",
        mime="text/csv"
    )

    st.subheader("Registros de compras concluídas")

    evidencias = consultar("""
        SELECT
            timestamp,
            order_id,
            order_value,
            service,
            event,
            trace_id,
            status
        FROM logs
        WHERE event = 'purchase_completed'
        LIMIT 20
    """)

    st.dataframe(evidencias)


    st.divider()
    st.subheader("Conclusão")

    total_formatado = f"{total:,}".replace(",", ".")
    erros_formatado = f"{erros:,}".replace(",", ".")
    taxa_formatada = f"{taxa:.2f}".replace(".", ",")

    st.write(
        f"Durante a análise, foram encontrados "
        f"{total_formatado} eventos distribuídos em "
        f"{servicos_total} serviços. Desse total, "
        f"{erros_formatado} apresentaram erros HTTP, "
        f"representando {taxa_formatada}% dos registros."
    )

    st.write(
        "Os serviços checkout-service e payment-gateway "
        "apresentaram uma quantidade elevada de erros "
        "em alguns horários, principalmente nos dias "
        "7 e 8 de dezembro."
    )

    st.write(
        "Através dos gráficos e tabelas, foi possível "
        "observar os horários com mais tráfego, as falhas "
        "nos serviços e o tempo de resposta das transações."
    )

    st.write(
        "Também foi possível analisar as compras concluídas "
        "e calcular a receita sem contabilizar o mesmo "
        "pedido mais de uma vez."
    )


st.sidebar.divider()
st.sidebar.caption("Ana Letícia Alves Bezerra")
