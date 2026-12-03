#!/usr/bin/env python3
import html
import re
import requests
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup

BINLIST_URL = "https://lookup.binlist.net/{bin_number}"


def obtener_menu_herramientas():
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("💳 BIN CHECK", callback_data="btn_herr_bin"))
    markup.add(InlineKeyboardButton("⬅️ Volver al Menú", callback_data="btn_volver_menu"))
    return markup


def _limpiar(valor, defecto="No disponible"):
    if valor is None:
        return defecto
    resultado = str(valor).strip()
    return resultado if resultado else defecto


def _mayusculas(valor):
    resultado = _limpiar(valor)
    if resultado == "No disponible":
        return resultado
    return resultado.upper()


def _bandera_pais(codigo):
    codigo = _limpiar(codigo, "").upper()
    if len(codigo) != 2 or not codigo.isalpha():
        return "🌎"
    return "".join(chr(ord(letra) + 127397) for letra in codigo)


def consultar_bin_sync(bin_6):
    headers = {
        "Accept-Version": "3",
        "User-Agent": "TelegramBINBot/1.0",
    }
    respuesta = requests.get(
        BINLIST_URL.format(bin_number=bin_6),
        headers=headers,
        timeout=15,
    )

    if respuesta.status_code == 404:
        raise ValueError("BIN no encontrado")

    if respuesta.status_code == 429:
        raise RuntimeError("Límite de la API alcanzado")

    respuesta.raise_for_status()

    datos = respuesta.json()
    banco = datos.get("bank") or {}
    pais = datos.get("country") or {}
    prepaid = datos.get("prepaid")

    if prepaid is True:
        prepaid_texto = "SÍ"
    elif prepaid is False:
        prepaid_texto = "NO"
    else:
        prepaid_texto = "NO DISPONIBLE"

    return {
        "bin": bin_6,
        "bank_name": banco.get("name"),
        "scheme": datos.get("scheme"),
        "card_type": datos.get("type"),
        "card_level": datos.get("brand"),
        "prepaid": prepaid_texto,
        "country_name": pais.get("name"),
        "country_alpha2": pais.get("alpha2"),
        "country_numeric": pais.get("numeric"),
        "currency": pais.get("currency"),
    }


def formatear_resultado_bin(datos):
    bin_number = html.escape(_limpiar(datos.get("bin")))
    banco = html.escape(_mayusculas(datos.get("bank_name")))
    marca = html.escape(_mayusculas(datos.get("scheme")))
    tipo = html.escape(_mayusculas(datos.get("card_type")))
    nivel = html.escape(_mayusculas(datos.get("card_level")))
    prepago = html.escape(_mayusculas(datos.get("prepaid")))

    pais = html.escape(_mayusculas(datos.get("country_name")))
    codigo_pais = _mayusculas(datos.get("country_alpha2"))
    numero_pais = html.escape(_mayusculas(datos.get("country_numeric")))
    moneda = html.escape(_mayusculas(datos.get("currency")))

    bandera = _bandera_pais(datos.get("country_alpha2"))

    return (
        "💳 <b>BIN CHECKER</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        f"🔢 <b>BIN:</b> <code>{bin_number}</code>\n\n"
        "🏦 <b>INFORMACIÓN BANCARIA</b>\n"
        f"├ <b>Banco:</b> {banco}\n"
        f"├ <b>Marca:</b> {marca}\n"
        f"├ <b>Tipo:</b> {tipo}\n"
        f"├ <b>Nivel:</b> {nivel}\n"
        f"└ <b>Prepago:</b> {prepago}\n\n"
        f"{bandera} <b>INFORMACIÓN DEL PAÍS</b>\n"
        f"├ <b>País:</b> {pais}\n"
        f"├ <b>Código:</b> <code>{html.escape(codigo_pais)}</code>\n"
        f"├ <b>ISO numérico:</b> <code>{numero_pais}</code>\n"
        f"└ <b>Moneda:</b> <code>{moneda}</code>\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        '🤖 Bot de <a href="https://t.me/juanper33z">@juanper33z</a>'
    )


def solicitar_bin_check(bot, chat_id):
    msg = bot.send_message(
        chat_id,
        "💳 <b>BIN CHECK</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "Envía de <b>6 a 16 dígitos</b> (solo se leerán los <b>primeros 6 dígitos</b> para consultar el BIN):",
        parse_mode="HTML",
    )
    bot.register_next_step_handler(msg, _procesar_entrada_bin, bot)


def _procesar_entrada_bin(message, bot):
    chat_id = message.chat.id
    texto = (message.text or "").strip()
    digitos = re.sub(r"\D", "", texto)

    if not (6 <= len(digitos) <= 16):
        bot.send_message(
            chat_id,
            "❌ Debes enviar entre <b>6 y 16 dígitos</b> (solo se tomarán los primeros 6).",
            parse_mode="HTML",
        )
        return

    bin_6 = digitos[:6]
    estado_msg = bot.send_message(
        chat_id,
        f"🔎 Consultando <code>{bin_6}</code>...",
        parse_mode="HTML",
    )

    try:
        datos = consultar_bin_sync(bin_6)
        resultado = formatear_resultado_bin(datos)
        bot.edit_message_text(
            resultado,
            chat_id=chat_id,
            message_id=estado_msg.message_id,
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
    except ValueError:
        bot.edit_message_text(
            f"❌ No se encontró información para el BIN {bin_6}.",
            chat_id=chat_id,
            message_id=estado_msg.message_id,
        )
    except RuntimeError:
        bot.edit_message_text(
            "⚠️ Se alcanzó el límite de la API de BIN.",
            chat_id=chat_id,
            message_id=estado_msg.message_id,
        )
    except requests.Timeout:
        bot.edit_message_text(
            "⚠️ La consulta tardó demasiado.",
            chat_id=chat_id,
            message_id=estado_msg.message_id,
        )
    except Exception:
        bot.edit_message_text(
            "⚠️ Ocurrió un error al consultar el BIN.",
            chat_id=chat_id,
            message_id=estado_msg.message_id,
        )
