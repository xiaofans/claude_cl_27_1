import dash
import dash_core_components as dcc
import dash_html_components as html
from ts_trading_s import TSTradingS
from ts_data_source import TSDataSource
import plotly.graph_objects as go

#http://127.0.0.1:8050/2021-11-26X002299.szX30min  t
#https://stackoverflow.com/questions/62788628/modulenotfounderror-no-module-named-fcntl
from ts_hx_chart import buy_sell
from waitress import serve
import plotly.graph_objects as go

from db.basic.DailyStockHangYeModel import get_sort_hangye_day_reocrd as get_sort_hangye_day_reocrd

from db.basic.CondidateStockModel import get_candidate_stock

import datetime


external_stylesheets = ['https://codepen.io/chriddyp/pen/bWLwgP.css']

app = dash.Dash(__name__, external_stylesheets=external_stylesheets)
server = app.server

app.layout = html.Div([
    # represents the URL bar, doesn't render anything
    dcc.Location(id='url', refresh=False),
    # content will be rendered in this element
    html.Div(id='page-content')
])


@app.callback(dash.dependencies.Output('page-content', 'children'),
              [dash.dependencies.Input('url', 'pathname')])
def display_page(pathname):
    print('pathname:',pathname)
    if 'today' in pathname:
        return display_today_dapan_page()
    elif 'zsX' in pathname:
        return display_zs_page(pathname)
    else:
        return display_cl_page(pathname)

def display_today_dapan_page():
    tsds = TSDataSource()
    hangye_list = get_sort_hangye_day_reocrd(tsds.getCurrentDate())
    labels = []
    values = []
    for hl in hangye_list:
        labels.append(hl.hangyename)
        values.append(hl.count)
    fig = go.Figure(data=[go.Pie(labels=labels, values=values)],layout=go.Layout(height=900))
    return html.Div([
        dcc.Graph(figure=fig)
    ])


def display_zs_page(pathname):
    code = pathname.split('X')[1]
    edate = pathname.split('X')[2]
    stock_list = get_candidate_stock(code=code,candidateDate=edate)
    arr = []
    for s in stock_list:
        arr.append(s)
    info = arr[0]
    tsds = TSDataSource()
    trades = TSTradingS()
    df = tsds.getStockInfoFreq(code, tsds.getStartByEdate(edate, 100), edate,
                               'D')
    print(df)
    fig = go.Figure(data=[go.Candlestick(x=df['trade_date'],
                                         open=df['open'],
                                         high=df['high'],
                                         low=df['low'],
                                         close=df['close'],
                                         text=df['trade_date'],
                                         line=dict(width=6)
                                         )], layout=go.Layout(height=900))

    zs30 = info.sub30ZSInfo
    zs30_start_date = format_date_1(info.sub30ZSStartTime)
    zs30_end_date = format_date_1(info.sub30ZSEndTime)
    zs30_start_index_list = df.loc[df['trade_date']==zs30_start_date].index.tolist()
    zs30_end_index_list = df.loc[df['trade_date']==zs30_end_date].index.tolist()
    zs30_start_index = 0
    if len(zs30_start_index_list) >0:
        zs30_start_index = zs30_start_index_list[0]
    zs30_end_index = 0
    if len(zs30_end_index_list) >0:
        zs30_end_index = zs30_end_index_list[0]

    zs15 = info.sub15ZSInfo
    zs15_start_date = format_date_1(info.sub15ZSStartTime)
    zs15_end_date = format_date_1(info.sub15ZSEndTime)
    zs15_start_index_list = df.loc[df['trade_date'] == zs15_start_date].index.tolist()
    zs15_end_index_list = df.loc[df['trade_date'] == zs15_end_date].index.tolist()
    zs15_start_index = 0
    if len(zs15_start_index_list) > 0:
        zs15_start_index = zs15_start_index_list[0]
    zs15_end_index = 0
    if len(zs15_end_index_list) > 0:
        zs15_end_index = zs15_end_index_list[0]

    zs05 = info.sub05ZSInfo
    zs05_start_date = format_date_1(info.sub05ZSStartTime)
    zs05_end_date = format_date_1(info.sub05ZSEndTime)
    zs05_start_index_list = df.loc[df['trade_date'] == zs05_start_date].index.tolist()
    zs05_end_index_list = df.loc[df['trade_date'] == zs05_end_date].index.tolist()
    zs05_start_index = 0
    if len(zs05_start_index_list) > 0:
        zs05_start_index = zs05_start_index_list[0]
    zs05_end_index = 0
    if len(zs05_end_index_list) > 0:
        zs05_end_index = zs05_end_index_list[0]

    if zs30_start_index > 0 and zs30_end_index > 0:
        fig.add_shape(type="rect",
                      x0=zs30_start_index, y0=eval(zs30)['zd'], x1=zs30_end_index, y1=eval(zs30)['zg'],
                      line=dict(color="RoyalBlue"),
                      )

    if zs15_start_index > 0 and zs15_end_index > 0:
        fig.add_shape(type="rect",
                      x0=zs15_start_index, y0=eval(zs15)['zd'], x1=zs15_end_index, y1=eval(zs15)['zg'],
                      line=dict(color="red"),
                      )


    if zs05_start_index > 0 and zs05_end_index>0:
        fig.add_shape(type="rect",
                      x0=zs05_start_index, y0=eval(zs05)['zd'], x1=zs05_end_index, y1=eval(zs05)['zg'],
                      line=dict(color="yellow"),
                      )

    return html.Div([
        dcc.Graph(figure=fig)
    ])

def format_date_1(date):
    d = datetime.datetime.strptime(date, '%Y-%m-%d %H:%M:%S')
    return d.strftime('%Y%m%d')

def display_cl_page(pathname):
    pathInfo = str(pathname).split('/')[1].split('X')
    print('pathInfo:', pathInfo)
    date = pathInfo[0]
    code = pathInfo[1]
    freq = pathInfo[2]
    print('date:', date, 'code:', code, 'freq:', freq)
    tsds = TSDataSource()
    trades = TSTradingS()
    df = tsds.getStockInfoFreq(code, tsds.getStartByEdate(date, 250 * 2 * 2 * 2), date,
                               freq)

    # df = df.rename(columns={"trade_time": "datetimeOri"})
    print(df)
    df1, lines,tails, pro_a, buy_list = buy_sell(code, date, df, freq)
    print(df1)
    ldf1 = len(df1)+1
    ldf1_s = ldf1/2

    fig = go.Figure(data=[go.Candlestick(x=df1.index,
                                         open=df1['open'],
                                         high=df1['high'],
                                         low=df1['low'],
                                         close=df1['close'],
                                         text=df1['trade_time'],
                                         line=dict(width=6)
                                         )], layout=go.Layout(height=900))
    for line in lines:
        fig.add_shape(type="line",
                      xref="x", yref="y",
                      x0=line[0][0], y0=line[0][1], x1=line[1][0], y1=line[1][1],
                      line=dict(
                          color="LightSeaGreen",
                          width=2,
                      ),
                      )
    print('tails:',tails)
    for pivot in pro_a:
        fig.add_shape(type="rect",
                      x0=pivot.start_index, y0=pivot.zd, x1=pivot.end_index, y1=pivot.zg,
                      line=dict(color="RoyalBlue"),
                      )
        fig.add_shape(type="rect",
                      x0=pivot.start_index, y0=pivot.dd, x1=pivot.end_index, y1=pivot.gg,
                      line=dict(color="red"),
                      )
        fig.add_trace(go.Scatter(
            x=[pivot.start_index, pivot.end_index],
            y=[pivot.zd, pivot.zg],
            text=["zd:" + str(pivot.zd) + " dd:" + str(pivot.dd), "zg:" + str(pivot.zg) + "GG:" + str(pivot.gg)],
            mode="text",
        ))
        fig.update_shapes(dict(xref='x', yref='y'))

    fig.add_vrect(
        x0=0, x1=0,
        fillcolor="LightSalmon", opacity=0.5,
        layer="below", line_width=0,
    )

    fig.update_layout(xaxis=dict(
        rangeslider=dict(
            visible=True
        )
    ))

    return html.Div([
        dcc.Graph(figure=fig)
    ])

if __name__ == '__main__':
    #app.run_server(debug=False)
    serve(server, host='0.0.0.0', port=8050)