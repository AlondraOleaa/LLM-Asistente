from cliente.cliente_ollama import consultar_modelo

def test_conectar_con_ollama():
    mensajes = [
        {
            "role": "user",
            "content": "Hola, preséntate brevemente."
        }
    ]
    respuesta = consultar_modelo(mensajes)
    assert respuesta is not None
    assert respuesta.message is not None
    assert respuesta.message.content.strip() != ""
