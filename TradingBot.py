# -*- coding: utf-8 -*-
from flask import Flask, request
import requests
import threading
import time
import yfinance as yf

app = Flask(__name__)

# ==========================================
# CONFIGURACIÓN (RELLENA TUS DATOS AQUÍ)
# ==========================================
TELEGRAM_TOKEN = "8660896413:AAGrZElu2biNYJbBVvxIewWampme9MRkSrs"
CHAT_ID = "-1003981974533"
SIMBOL_ORO = "GC=F"  # Ticker de Yahoo Finance para el Oro (Futuros)
# ==========================================

def enviar_mensaje(texto):
    """Envía notificaciones a tu Telegram personal"""
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        payload = {"chat_id": CHAT_ID, "text": texto}
        requests.post(url, data=payload)
    except Exception as e:
        print(f"Error con Telegram: {e}")

def obtener_precio_real():
    """Consulta el precio actual del mercado"""
    try:
        gold = yf.Ticker(SIMBOL_ORO)
        data = gold.history(period="1d", interval="1m")
        if not data.empty:
            return float(data['Close'].iloc[-1])
    except Exception as e:
        print(f"Error de red al obtener precio: {e}")
    return None

def monitor_trade(trade):
    """Vigila la operación en segundo plano sin detener el bot"""
    tipo = trade["type"]
    tp = trade["tp"]
    sl = trade["sl"]
    
    print(f"✅ Monitoreo iniciado: {tipo} | TP: {tp} | SL: {sl}")
    
    while True:
        precio = obtener_precio_real()
        
        if precio:
            # Lógica para COMPRAS
            if tipo == "BUY":
                if precio >= tp:
                    enviar_mensaje(f"💰 TP ALCANZADO (BUY)\nPrecio: {precio}\n¡Operación cerrada en profit!")
                    break
                if precio <= sl:
                    enviar_mensaje(f"🛑 SL ALCANZADO (BUY)\nPrecio: {precio}\nOperación cerrada en pérdida.")
                    break
            
            # Lógica para VENTAS
            elif tipo == "SELL":
                if precio <= tp:
                    enviar_mensaje(f"💰 TP ALCANZADO (SELL)\nPrecio: {precio}\n¡Operación cerrada en profit!")
                    break
                if precio >= sl:
                    enviar_mensaje(f"🛑 SL ALCANZADO (SELL)\nPrecio: {precio}\nOperación cerrada en pérdida.")
                    break
        
        time.sleep(10) # Revisa el precio cada 10 segundos

@app.route('/webhook', methods=['POST'])
def webhook():
    """Recibe las señales de TradingView"""
    try:
        data = request.json
        if not data:
            return {"status": "error"}, 400

        trade = {
            "type": data.get("signal").upper(),
            "entry": float(data.get("entry")),
            "tp": float(data.get("tp")),
            "sl": float(data.get("sl"))
        }

        # Notificación inmediata a Telegram
        enviar_mensaje(f"🔔 SEÑAL RECIBIDA\n{trade['type']} XAUUSD\nEntrada: {trade['entry']}\nTP: {trade['tp']}\nSL: {trade['sl']}")

        # Iniciar hilo de vigilancia
        threading.Thread(target=monitor_trade, args=(trade,), daemon=True).start()

        return {"status": "success"}, 200
    except Exception as e:
        print(f"Error en el receptor: {e}")
        return {"status": "error"}, 500

if __name__ == '__main__':
    print("🚀 Bot de Trading activado y esperando señales...")
    app.run(host='0.0.0.0', port=5000)