import plotly.express as px

def revenue_chart(data):
    fig = px.line(data, x="month", y="revenue", markers=True, title="Havi bevétel")
    fig.update_xaxes(type="category")
    fig.update_layout(xaxis_title="Hónap", yaxis_title="Bevétel (Ft)",
                      hovermode="x unified", template="plotly_white")
    fig.update_yaxes(tickformat=",.0f", ticksuffix=" Ft")
    return fig

def product_chart(data):
    fig = px.bar(data.sort_values("revenue"), x="revenue", y="product",
                 orientation="h", title="Top 10 termék bevétel szerint")
    fig.update_layout(xaxis_title="Bevétel (Ft)", yaxis_title="Termék",
                      template="plotly_white")
    fig.update_xaxes(tickformat=",.0f", ticksuffix=" Ft")
    return fig

def category_chart(data):
    fig = px.bar(data, x="category", y="revenue", title="Bevétel kategóriánként")
    fig.update_layout(xaxis_title="Kategória", yaxis_title="Bevétel (Ft)",
                      template="plotly_white")
    fig.update_yaxes(tickformat=",.0f", ticksuffix=" Ft")
    return fig
