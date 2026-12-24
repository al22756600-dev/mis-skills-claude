# Mis skills de Claude

## vender-marketplace

Ayuda a vender en Facebook Marketplace México, en español y en pesos: publicaciones desde fotos, precios, mensajes, negociación, entregas y registro de ventas.

- `SKILL.md`: las instrucciones, con las 13 funciones.
- `scripts/piloto.py`: decide qué mensajes se contestan solos. Ante la duda, espera. No envía nada ni se conecta a internet.
- `scripts/probar.py`: pruebas. Se corren con `python3 vender-marketplace/scripts/probar.py`.

El piloto automático viene apagado. Automatizar Facebook sin su permiso puede hacer que limiten la cuenta.

### Instalar

Comprime la carpeta `vender-marketplace` en un ZIP y súbela en Claude: Plugins, Add, Upload plugin.

### Qué no subir aquí

Precios mínimos, chats, domicilios, teléfonos, contraseñas ni cookies.

### Créditos

Adaptación de [marketplace-skill](https://github.com/maverickmaltin/marketplace-skill), de Maverick Maltin, con licencia MIT (ver `vender-marketplace/LICENSE`).
