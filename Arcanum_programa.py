#Llibrerias
import json
import tkinter as tk
from PIL import Image, ImageTk
from tkinter import scrolledtext
import threading
import requests
import base64
from datetime import datetime
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization, hashes
import os
from tkinter import filedialog, messagebox
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import secrets
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
from getpass import getpass
import io
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization
import re
import carrgar_logo


# Servidor Firebase
FIREBASE_URL = "https://chatapp-91a1d-default-rtdb.europe-west1.firebasedatabase.app/"

# Variables globales
lastIdRecibed = 0
zona_mensajes = None
entrada_texto = None
username = None
usernameTx = None
public_nTX = None
public_eTX = None
priv_key = None
Windowsuser = None
mensaje_error = None
imagenes_chat = []
imagenes_chat_paths = []
entrada_arxiu = None
app_import_photo = None
encrypted_output = None
import_photo_dir = None
privKeyPhoto = None
ventana = None

""""Per qüestions de comoditat, el que s'ha fet ha sigut crear variables amb uns valors fixos com colors, mides de lletres, fons... 
Per una raó, cada cop que s'utilitzin no fa falta escriure els valors sinó que solament mencionar la variable desitjada."""

BG_COLOR = "#0A1C2B"          # Color de fons principal
FG_COLOR = "#00E5FF"          # Color de text principal
BT_COLOR = "#0A1C2B"          # Butó text color
ACCENT_COLOR = "#00E5FF"      # Color d'accent
BTN_HOVER = "#00E5FF"         # Color hover per a botons
ENTRY_BG = "#172A3A"          # Fons camps d'entrada
TEXT_BG = "#172A3A"           # Fons àrea de text
MSG_SENT_BG = "#172A3A"       # Missatges enviats
MSG_RECEIVED_BG = "#172A3A"   # Missatges rebuts
FONT_TITLE = ("Courier", 16, "bold")  # Font títols
FONT_NORMAL = ("Courier", 12)         # Font normal
FONT_SMALL = ("Courier", 10)          # Font text petit


def on_closing():
    #Tots els missatges que es troben en la "zona_mesatjes" es guardaran localment i es tancarà la conversació
    if saveChatLocal(zona_mensajes):  # Guarda el xat abans de tancar
        ventana.destroy()  # Tanca la finestra després de desar


"""S'agafa el valor de la global usarem i es guarda com IS_username de la mateixa manera amb la priv_key per tenir-les en aquest codi.
 La variable transmet del codi "Arcanum_Inici_Sessio.py" a "Arcanum_programa.py",
ja que en el primer es recull el nom i en el segon també es fa ús."""
def transferUserName(IS_username):
    global username
    username = IS_username

def transferPrivKey(IS_priv_key):
    global priv_key
    priv_key = IS_priv_key

#=====================================================================================================================================================
#=====================================================================================================================================================
#=====================================================================================================================================================
#=====================================================================================================================================================


"""En la base de dades es busca la clau pública del mateix usuari, això es fa,
 ja que posteriorment es farà ús per encriptar els xats que es guarden localment (es farà ús de doble xifratge AES+RSA per garantir la màxima seguretat,
 perquè els xats poden contenir informació delicada)."""
def obtener_clave_publica_desde_bd():
    try:
        global username
        # 1. Obtener datos de Firebase
        url = f"{FIREBASE_URL}users/{username}.json"
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        
        if not data or "public_key_n" not in data or "public_key_e" not in data:
            print("No s’ha trobat la clau pública de l’usuari a la base de dades.")
            return None
        
        # 2. Convertir strings a enteros
        n = int(data["public_key_n"])
        e = int(data["public_key_e"])
        
        # 3. Reconstruir objeto RSAPublicKey
        public_numbers = rsa.RSAPublicNumbers(e, n)
        pub_key = public_numbers.public_key()
        
        return pub_key
    
    except Exception as e:
        print(f"Error en obtenir la clau pública: {e}")
        return None

def extraer_texto_con_marcas(text_widget, imagenes_chat_paths):
    """Els xats s'encripten i es guarden localment. No es pot encriptar tot de cop, sinó que s'han d'encriptar per separat les imatges i els textos, pels textos el que es fa és el següent:
      S'encripta tots els textos i quan es troba una imatge s'escriu la direcció de la imatge per així quan es desencripti al trobar la direcció es buscarà i s'obrirà.
    """
    resultado = ""
    index = "1.0"
    img_index = 0  # per identificar imatges en ordre
    
    contenido = text_widget.dump("1.0", tk.END, image=True, text=True)
    
    for tipo, valor, pos in contenido:
        if tipo == 'text':
            resultado += valor
        elif tipo == 'image':
            # Inserir marcador amb el nom del fitxer corresponent (per img_index)
            img_path = imagenes_chat_paths[img_index]
            img_name = os.path.basename(img_path)
            resultado += f"[IMAGE:{img_name}]"  
            img_index += 1
    
    return resultado


"""En aquest punt el que es fa és guardar localment tots els xats, ja que en cas d'haver-hi neteja en servidors o qualsevol altre problema es tindrà els xats guardats localment. 
Per fer-ho amb una alta seguretat cada xat té la seva pròpia clau AES amb la qual el contingut està xifrat i aquesta clau AES està xifrada amb la clau pública de l'usuari. 
Per aquesta raó quan l'usuari vulgui accedir al contingut primer haurà de posar el "password",
amb aquest obtindrà la seva clau privada, aquesta permetrà desxifrar la clau AES de la conversació i podrà accedir al contingut."""
def saveChatLocal(zona_mensajes):
    global usernameTx, username, lastIdRecibed, imagenes_chat_paths
    try:
        pub_key = obtener_clave_publica_desde_bd()

        """S'habilita l'opció d'escriure del witget per poder extreure el contingut, s'utilitza UTF-8 per poder guardar caràcters especials com: ñ, à, á, è, é, 😀, 😁, 🤢,🦁 ... 
        I una vegada acabat el procés es deshabilita."""
        zona_mensajes.config(state='normal')
        contenido_chat_con_marcas = extraer_texto_con_marcas(zona_mensajes, imagenes_chat_paths).encode('utf-8')
        zona_mensajes.config(state='disabled')

        """Es genera una clau aleatòria de AES-128 (com que els xats no s'envien a cap lloc no fa falta utilitzar AES-256, ja que comparat amb el 128 aquest és més ràpid d'aplicar)
          i per qüestions d'eficiència "Fernet" ens ajuda a aplicar AES-128 mode CBC de manera ràpida."""
        aes_key = Fernet.generate_key()
        cipher = Fernet(aes_key)
        encrypted_content = cipher.encrypt(contenido_chat_con_marcas)

        #S'encripta la clau AES-128 amb la clau pública de RSA
        encrypted_aes_key = pub_key.encrypt(
            aes_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )

        #Es guarda localment el contingut i la clau AES en un arxiu anomenat{usernameTx}_{username}_chat.enc".
        os.makedirs("Chats", exist_ok=True)
        with open(f"Chats/{usernameTx}_{username}_chat.enc", "wb") as f:
            f.write(encrypted_content)
        with open(f"Chats/{usernameTx}_{username}_chat.key", "wb") as f:
            f.write(encrypted_aes_key)

        """A més es guarden l'ID de l'últim missatge (Això es fa per una raó:
        En obrir la conversació l'app veu que l'últim missatge enviat és xxxxx si troba missatges en la base de dades més antiga que l'última ID guardada no fa res,
        però si troba més nous els posa a la conversació.
        Això permet enviar missatges a persones que no estan connectades al mateix temps) i les imatges."""

        meta_data = {
            "lastIdRecibed": lastIdRecibed,
            "imagenes": imagenes_chat_paths
        }
        with open(f"Chats/{usernameTx}_{username}_chat.meta", "w") as f:
            json.dump(meta_data, f)

        return True
    except Exception as e:
        print(f"Error al guardar el chat: {e}")
        return False

#En aquest apartat s'obren els xats guardats (si hi ha) i es posen en els witget. 
def load_previous_chat(zona_mensajes, usernameTx, username, priv_key):
    global lastIdRecibed, imagenes_chat, imagenes_chat_paths
    try:
        chat_file = f"Chats/{usernameTx}_{username}_chat.enc"
        key_file = f"Chats/{usernameTx}_{username}_chat.key"
        meta_path = f"Chats/{usernameTx}_{username}_chat.meta"

        if not (os.path.exists(chat_file) and os.path.exists(key_file) and os.path.exists(meta_path)):
            return False

        # Leer clave AES cifrada
        with open(key_file, "rb") as f:
            encrypted_aes_key = f.read()

        aes_key = priv_key.decrypt(
            encrypted_aes_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )

        # Desencriptar chat
        cipher = Fernet(aes_key)
        with open(chat_file, "rb") as f:
            encrypted_chat = f.read()
        decrypted_chat = cipher.decrypt(encrypted_chat).decode('utf-8')

        # Cargar metadatos (imatges i ID últim missatge)
        with open(meta_path, "r") as f:
            meta_data = json.load(f)
            lastIdRecibed = meta_data.get("lastIdRecibed", lastIdRecibed)
            imagenes_paths = meta_data.get("imagenes", [])

        imagenes_chat = []
        imagenes_chat_paths = []

        # Preparar widget
        zona_mensajes.config(state='normal')
        zona_mensajes.delete("1.0", tk.END)
        zona_mensajes.tag_configure('left', justify='left')
        zona_mensajes.tag_configure('right', justify='right')

        # Procesar cada línea como un mensaje
        for linea in decrypted_chat.splitlines():
            if not linea.strip():
                continue
            
            # Guardar los espacios iniciales
            espacios_iniciales = linea[:len(linea) - len(linea.lstrip())]

            # Eliminar espacios iniciales antes de comprobar
            linea_strip = linea.lstrip()

            # Si es imagen
            if linea_strip.startswith("[IMAGE:") and linea_strip.endswith("]"):
                img_nombre = linea_strip[len("[IMAGE:"):-1].strip()

                if img_nombre.startswith(f"{usernameTx}_") or img_nombre.startswith(f"{usernameTx}{username}_"):
                    # Buscar primero en las rutas guardadas
                    ruta_img = next((p for p in imagenes_paths if os.path.basename(p) == img_nombre), None)

                    #Si no el troba busca en la carpeta Chats i si la troba allà guarda aquella ruta.
                    if not ruta_img:
                        posible_ruta = os.path.join("Chats", img_nombre)
                        if os.path.exists(posible_ruta):
                            ruta_img = posible_ruta

                    # Mostrar imagen si existe
                    if ruta_img and os.path.exists(ruta_img):
                        zona_mensajes.insert(tk.END, espacios_iniciales)  # restaurar espais
                        img = tk.PhotoImage(file=ruta_img)
                        imagenes_chat.append(img)
                        imagenes_chat_paths.append(ruta_img)
                        zona_mensajes.image_create(tk.END, image=img)
                        zona_mensajes.insert(tk.END, "\n\n")
                    else:
                        zona_mensajes.insert(tk.END, espacios_iniciales + f"[No s’ha trobat la imatge.: {img_nombre}]\n", 'left')
                continue

            # Agafa el missatge, el divideix en paraules i agafa la primera si coincideix amb el username el posa a la dreta del xat si no a l'esquerra.
            primer_token = linea.split()[0].rstrip(":")
            if primer_token == username:
                zona_mensajes.insert(tk.END, linea + "\n", 'right')
            else:
                zona_mensajes.insert(tk.END, linea + "\n", 'left')

        zona_mensajes.config(state='disabled')
        zona_mensajes.see(tk.END)
        return True

    except Exception as e:
        print(f"Error en carregar el xat: {e}")
        return False



#=====================================================================================================================================================
#=====================================================================================================================================================
#=====================================================================================================================================================
#=====================================================================================================================================================
# ===============================================================Imatges==============================================================================
"""En aquest apartat s'obre la direcció de la imatge que està en bytes i es passa a base64 amb "base64.b64encode(image_bytes)",
 aquest resultat codificat en base64 es transforma a una cadena normal de text amb".decode('utf-8')". 
Això permet obtenir la imatge com un text que conté la seva versió Base64."""
def get_image_as_text(image_path):
    with open(image_path, 'rb') as img_file:
        image_bytes = img_file.read()
        return base64.b64encode(image_bytes).decode('utf-8')
    


def encriptar_arxiu():

    #Si no s'introdueix una imatge surt una avis de error ( messagebox.showerror).
    global import_photo_dir, entrada_arxiu, app_import_photo, encrypted_output, privKeyPhoto
    import_photo_dir = entrada_arxiu.get()
    if not import_photo_dir:
        messagebox.showerror("Error", "Si us plau, introdueix el nom d'un arxiu.")
        return
    #Si s'introdueix una direcció inexistent també s'avisa.
    if not os.path.exists(import_photo_dir):
        messagebox.showerror("Error", "L'arxiu no existeix.")
        return
    
    # Generar contrasenya aleatòria (Si tot està correcte es crea una clau AES perquè després s'utilitzarà per encriptar la imatge.)
    contrasenya = generar_contrassenya()
    privKeyPhoto = contrasenya
    
    # Process d'encriptació
    try:
        image_text = get_image_as_text(import_photo_dir)
        encrypted_output = encrypt_text(image_text, contrasenya)
        messagebox.showinfo("Èxit", f"Arxiu encriptat amb èxit!")
        enviaImostraImatge()
        # Tancar la finestra després de l'èxit
        app_import_photo.destroy()
    except Exception as e:
        messagebox.showerror("Error", f"S’ha produït un error durant el xifratge: {str(e)}")


#Aquesta funció serveix per crear una finestra per on buscar la imatge en el teu dispositiu.
def seleccionar_arxiu():
    global entrada_arxiu
    arxiu = filedialog.askopenfilename()
    if arxiu:
        #Si se selecciona alguna imatge el primer pas és treure tot el que estigui escrit en la capçalera d'entrada () i després s'inverteix la direcció de la imatge.  
        entrada_arxiu.delete(0, tk.END)
        entrada_arxiu.insert(0, arxiu)

#En aquesta funció es crea la finestra que s'obre quan en el xat es polsa el botó "Enviar Imatge", s'introdueixen la mida, els textos, els botons, logos...
def importadorImagenesPage():
    global entrada_arxiu, app_import_photo
    # Configuració de la finestra
    app_import_photo = tk.Toplevel()
    app_import_photo.title("Importa Imatge")
    app_import_photo.geometry("500x300")
    app_import_photo.configure(bg=BG_COLOR)
    
    # Cargar el logo:
    
    logo_icon = carrgar_logo.get_logo_icon()

    if logo_icon:
        app_import_photo.iconphoto(False, logo_icon)
        
    # Marc principal
    frame = tk.Frame(app_import_photo, bg=BG_COLOR, padx=20, pady=20)
    frame.pack(expand=True, fill=tk.BOTH)

    # Título
    tk.Label(frame, 
             text="Importar Imatge Arcanum", 
             font=FONT_TITLE, 
             bg=BG_COLOR, 
             fg=FG_COLOR).grid(row=0, column=0, columnspan=2, pady=(0, 20))

    # Etiqueta i entrada per l'arxiu
    tk.Label(frame, 
             text="Ruta de la imatge:", 
             font=FONT_NORMAL,
             bg=BG_COLOR,
             fg=FG_COLOR).grid(row=1, column=0, sticky='w', pady=5)
    
    entrada_arxiu = tk.Entry(frame, 
                            width=30,
                            font=FONT_NORMAL,
                            bg=ENTRY_BG,
                            fg=FG_COLOR,
                            insertbackground=FG_COLOR)
    entrada_arxiu.grid(row=2, column=0, padx=(0, 10))

    # Botó de selecció
    tk.Button(frame, 
              text="Seleccionar", 
              command=seleccionar_arxiu,
              font=FONT_NORMAL,
              bg=ACCENT_COLOR,
              fg=BT_COLOR,
              activebackground=BTN_HOVER,
              relief=tk.FLAT).grid(row=2, column=1, padx=5)

    # Frame addicional per centrar el botó
    button_frame = tk.Frame(frame, bg=BG_COLOR)
    button_frame.grid(row=3, column=0, columnspan=2, pady=20)
    
    # Botó d'encriptar 
    tk.Button(button_frame, 
              text="Encriptar i Enviar", 
              command=encriptar_arxiu,
              font=FONT_NORMAL,
              bg=ACCENT_COLOR,
              fg=BT_COLOR,
              activebackground=BTN_HOVER,
              relief=tk.FLAT,
              padx=20).pack()  # Añadido padx para controlar el ancho

    # Informació
    tk.Label(frame, 
             text="* Xifratge AES-256 actiu: màxima seguretat garantida.", 
             font=FONT_SMALL,
             bg=BG_COLOR,
             fg="#95a5a6").grid(row=4, column=0, columnspan=2)

    app_import_photo.mainloop()



"""En aquest apartat és el que s'encarrega de posar les imatges en el xat (widget), perfer-ho obre la imatge la limita a una mida (no pot superar els 200x200 pixels).
 Es transforma la imatge PIL a una PhotoImage (ImageTk.PhotoImage(img_pil)) que es pot mostrar al widgt (img_tk). 
Aquesta es guarda en  "imagenes_chat" perquè si no podrà provocar errors en el widget."""
def mostrar_imagen_en_chat(dirImatge):
    global zona_mensajes, imagenes_chat
    
    try:
        img_pil = Image.open(dirImatge)
        img_pil.thumbnail((200, 200))
        img_tk = ImageTk.PhotoImage(img_pil)
        
        imagenes_chat.append(img_tk)
        # Perquè no totes les imatges tinguin la mateixa direcció, el que les diferencia és l'índex, si és la primera imatge que s'han enviat els dos usuaris aquesta és la imatge amb índex =1, 
        # la segona índex=2 i així successivament.
        image_index = len(imagenes_chat)
        img_path = f"Chats/images/{usernameTx}_{username}_img{image_index}.png"
        imagenes_chat_paths.append(img_path)
        os.makedirs("Chats/images", exist_ok=True)
        img_tk._PhotoImage__photo.write(img_path, format='png')
        
        zona_mensajes.config(state='normal')
        # Inserir nom alineat a la dreta
        zona_mensajes.tag_configure('right', justify='right')
        zona_mensajes.insert(tk.END, f"{username} (enviado)\n", 'right')
        
        # Inserir espais per "empènyer" la imatge a la dreta
        zona_mensajes.insert(tk.END, "\t\t\t")  # Tabulacions per alinear a la dreta
        zona_mensajes.image_create(tk.END, image=img_tk)
        zona_mensajes.insert(tk.END, "\n\n")
        zona_mensajes.yview(tk.END)
        zona_mensajes.config(state='disabled')
    except Exception as e:
        zona_mensajes.config(state='normal')
        zona_mensajes.insert(tk.END, f"Error: {str(e)}\n")
        zona_mensajes.config(state='disabled')

"""En aquest punt serveix per esborrar tot el xat (text+ imatge) perfer-ho utilitza la funció "zona_mensajes.delete(1.0, tk.END)" 
que esborra des del inici fins al final i després la llista "imagenes_chat" la deixa buida. 
Al final desactiva l'alibilitat del widget."""
def borrar_mensajes():
    global zona_mensajes, imagenes_chat
    zona_mensajes.config(state='normal')
    zona_mensajes.delete(1.0, tk.END)
    imagenes_chat = []  # Vaciar la lista de referencias
    zona_mensajes.config(state='disabled')

#S'obre "encrypted_text" que té el format de "encrypt_text" (on pareixen línies "IV:..." i "Encrypted:...")i una clau. L'objectiu és desxifrar el text i retornar el contingut original.
def decrypt_text(encrypted_text, key):
    try:
        """El primer que es fa és dividir el text en línies (encrypted_text.splitlines()) i busca la que comença amb "IV: " i la que comença també amb "Encrypted:". 
        IV és el vector d'inicialització (que s'utilitza en AES mode CBC) i Encrypted és el missatge encriptat.Aquests dos paràmetres estan en base64 i es passen a bytes.
        Amb tot aquestes dades es desxifra el contingut de "ct", aquest ens retorna "pt" en bytes que es descodifiquen a text amb UTF-8. """
        lines = encrypted_text.splitlines()
        iv_line = next(line for line in lines if line.startswith("IV:"))
        encrypted_line = next(line for line in lines if line.startswith("Encrypted:"))

        iv = base64.b64decode(iv_line[3:])
        ct = base64.b64decode(encrypted_line[10:])

        cipher = AES.new(key, AES.MODE_CBC, iv)
        pt = unpad(cipher.decrypt(ct), AES.block_size)
        return pt.decode('utf-8')
    except Exception as e:
        raise ValueError(f"Error durant el desxifratge: {e}")
    
def generar_contrassenya():
    #contrasenya AES
    return secrets.token_urlsafe(32)[:32]

def encrypt_text(text, key):
    cipher = AES.new(key.encode('utf-8'), AES.MODE_CBC)
    ct_bytes = cipher.encrypt(pad(text.encode('utf-8'), AES.block_size))
    iv = base64.b64encode(cipher.iv).decode('utf-8')
    ct = base64.b64encode(ct_bytes).decode('utf-8')
    return f"IV:{iv}\nEncrypted:{ct}"
#=====================================================================================================================================================
#=====================================================================================================================================================
#=====================================================================================================================================================
#=====================================================================================================================================================
# ===============================================================Text=================================================================================


#Es fa una petició PUT a l'URL amb les següents dades, el missatge encriptat, message_id (cada missatge té el seu propi ID), el username i el receptor.
def sendMsg(msg, message_id, username, usernameTx):
    data = {"message": msg, "username": username, "reciver": usernameTx}
    url = f"{FIREBASE_URL}messages/{message_id}.json"
    response = requests.put(url, json=data)
    
    if response.status_code == 200:
        print("Missatge enviat amb ID:", message_id)
        return True
    else:
        print("Error en enviar missatge:", response.text)
        return False
    
def envia_texto():
    global zona_mensajes, entrada_texto, username, usernameTx, lastIdRecibed
    global public_nTX, public_eTX
    """S'introdueix el text (missatge sense encriptar) i s'encripta amb la clau pública de l'usuari amb què es vol fer contacte (n + e).
    Aquest missatge es transforma a Base64 (més fàcil de traspassar).
    Es crea l'ID del missatge que és el temps: any/mes/dia/hora/minut/segon."""
    texto = entrada_texto.get()
    if texto.strip():
        public_numbers = rsa.RSAPublicNumbers(public_eTX, public_nTX)
        public_key = public_numbers.public_key()

        encrypted = public_key.encrypt(
            texto.encode(),
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )

        encrypted_b64 = base64.b64encode(encrypted).decode()

        ahora = datetime.now()
        id = int(ahora.strftime('%Y%m%d%H%M%S'))
        #S'envia amb la funció "sendMSG"
        sendMsg(encrypted_b64, id, username, usernameTx)

        zona_mensajes.config(state='normal')
        zona_mensajes.tag_configure('right', justify='right')
        zona_mensajes.insert(tk.END, f"{username} (enviado): {texto}\n", 'right')
        zona_mensajes.config(state='disabled')
        zona_mensajes.yview(tk.END)
        entrada_texto.delete(0, tk.END)   

# ====================================================================================================================================================
#=====================================================================================================================================================
#=====================================================================================================================================================
#=====================================================================================================================================================
#=====================================================================================================================================================
# ===============================================================Base de  Dades=======================================================================


#Aquest apartat envia la petició GET a l'URL per obtenir els números públics de l'usuari que es vol fer comunicacions.
def findUserDB(usernameTx):
    url = f"{FIREBASE_URL}users/{usernameTx}.json"
    response = requests.get(url)

    if response.status_code == 200:
        user_data = response.json()
        if user_data and "public_key_n" in user_data and "public_key_e" in user_data:
            public_n = int(user_data["public_key_n"])
            public_e = int(user_data["public_key_e"])
            return True, public_n, public_e
        else:
            print("Claus públiques no trobades per a aquest usuari.")
            return False, None, None
    else:
        print("Error en cercar usuari a la base de dades:", response.text)
        return False, None, None
    


"""El primer pas és trucar la funció "getNewMsgFromDB" per obtenir l'últim missatge rebut amb la seva ID.
El contingut es desxifra, si és un text es fa amb la clau privada de RSA i s'actualitza "latsIdRecibed". 
Si és una imatge es desxifra la clau AES que està xifrada amb RSA i una vegada obtinguda la clau asimètrica, s'utilitza per desxifrar la imatge."""
def check_for_new_messages():
    global username, lastIdRecibed, priv_key

    msgRecibed, msgId, privKey = getNewMsgFromDB(username, lastIdRecibed)
    
    if msgRecibed is not None:
        if privKey == None:
            try:
                encrypted_bytes = base64.b64decode(msgRecibed)

                decrypted_bytes = priv_key.decrypt(
                    encrypted_bytes,
                    padding.OAEP(
                        mgf=padding.MGF1(algorithm=hashes.SHA256()),
                        algorithm=hashes.SHA256(),
                        label=None
                    )
                )

                mensaje = decrypted_bytes.decode()
                lastIdRecibed = msgId
                printRecibedMsg(mensaje)
            
            except Exception as e:
                print("Error en desencriptar el missatge:", e)
        
        else: 
            try:
                encrypted_bytes = base64.b64decode(privKey)

                photo_key = priv_key.decrypt(
                    encrypted_bytes,
                    padding.OAEP(
                        mgf=padding.MGF1(algorithm=hashes.SHA256()),
                        algorithm=hashes.SHA256(),
                        label=None
                    )
                )

                # Desencriptar foto
                image_decrypted_base64 = decrypt_text(msgRecibed, photo_key)
                image_bytes = base64.b64decode(image_decrypted_base64)

                image_stream = io.BytesIO(image_bytes)
                pil_image = Image.open(image_stream)

                # Limitar mida màxima (amplada 200px, alçada 400px)
                max_width, max_height = 200, 400
                pil_image.thumbnail((max_width, max_height), Image.LANCZOS)

                tk_image = ImageTk.PhotoImage(pil_image)

                imagenes_chat.append(tk_image)
                image_index = len(imagenes_chat)
                img_path = f"Chats/images/{usernameTx}_{username}_img{image_index}.png"
                imagenes_chat_paths.append(img_path)
                os.makedirs("Chats/images", exist_ok=True)
                pil_image.save(img_path, format='PNG')  # Guardar versión escalada

                zona_mensajes.config(state='normal')
                # Inseriu nom alineat a l'esquerra
                zona_mensajes.tag_configure('left', justify='left')
                zona_mensajes.insert(tk.END, f"{usernameTx}\n", 'left')

                # Insertar imagen escalada al xat (widged)
                zona_mensajes.image_create(tk.END, image=tk_image)
                zona_mensajes.insert(tk.END, "\n\n")
                zona_mensajes.yview(tk.END)
                zona_mensajes.config(state='disabled')

                lastIdRecibed = msgId

            except Exception as e:
                print("Error en desencriptar la imatge:", e)




"""S'envia una petició GET a la URL que llegeix tots els missatges que s'envien si compleix les 3 condicions retorna el contingut, l'ID i la clau privada xifrada (en imatges) si la té.
 Les tres condicions són aquestes: 1. Que la ID del missatge sigui més gran que "lastIdRecibed". 2. El destinatari és "username". 3. L'emissor del missatge és igual a "usernameTx"."""
def getNewMsgFromDB(username, ultimoIdRecibido):
    url = f"{FIREBASE_URL}messages.json"
    response = requests.get(url)
    
    if response.status_code == 200:
        messages = response.json()
        
        if not messages or not isinstance(messages, dict):
            return None, -1, None
        
        msgs = []
        for k, v in messages.items():
            try:
                #Llegeix el contingut de la base de dades.
                msg_id = int(k)
                msg_user = v.get("username", "")
                mgs_reciver = v.get("reciver", "")
                msg_text = v.get("message", "")
                mgs_priv_Key = v.get("privKey", None) 
                msgs.append((msg_id, msg_user, mgs_reciver, msg_text, mgs_priv_Key))
            except ValueError:
                continue

        msgs.sort()

        for msg_id, msg_user, mgs_reciver, msg_text, mgs_priv_Key in msgs:
            if msg_id > ultimoIdRecibido and msg_user != username and mgs_reciver == username and msg_user == usernameTx:
                return msg_text, msg_id, mgs_priv_Key
        
        return None, -1, None
    else:
        print("Error fetching messages:", response.text)
        return None, -1, None
    
    #És una funció per enviar imatges de manera similar que "sendMsg".
def sendPhoto(msg, message_id, privKey, username, usernameTx):
    data = {"message": msg, "username": username, "reciver": usernameTx, "privKey": privKey}
    url = f"{FIREBASE_URL}messages/{message_id}.json"
    response = requests.put(url, json=data)
    
    if response.status_code == 200:
        print("Missatge enviat amb ID:", message_id)
        return True
    else:
        print("Error en enviar missatge:", response.text)
        return False
    

def enviaImostraImatge():
    """Es mostra la imatge al widget, encripta la clau AES de la imatge amb RSA i s'envia la imatge encriptada (prèviament s'ha encriptat en la funció "encriptar_arxiu"),
      ID de la imatge, la clau AES encriptada, l'emissor i el receptor, per fer-ho es fa ús de la funció "sendPhoto"."""
    global import_photo_dir, encrypted_output, zona_mensajes, privKeyPhoto, public_nTX, public_eTX,username, usernameTx

    if import_photo_dir != None: 
        mostrar_imagen_en_chat(import_photo_dir)
        
        if privKeyPhoto.strip():
            public_numbers = rsa.RSAPublicNumbers(public_eTX, public_nTX)
            public_key = public_numbers.public_key()

            encrypted = public_key.encrypt(
                privKeyPhoto.encode(),
                padding.OAEP(
                    mgf=padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(),
                    label=None
                )
            )

            privKey_encrypted_b64 = base64.b64encode(encrypted).decode()

            ahora = datetime.now()
            id = int(ahora.strftime('%Y%m%d%H%M%S'))

            sendPhoto(encrypted_output, id, privKey_encrypted_b64, username, usernameTx)

        import_photo_dir = None
        privKeyPhoto = None



#=====================================================================================================================================================
#=====================================================================================================================================================
#=====================================================================================================================================================
#=====================================================================================================================================================
# ====================================================================================================================================================
# ===============================================================Interfaz=============================================================================


"""Posa el text rebut (de usernameTx) a l'esquerra, perfer-ho és necessari habilitar l'opció d'editar el widget (state='normal'). 
A més es posa un scroll automàtic per mostrar els missatges nous. Finalment, es deshabilita perquè l'usuari no pugui canviar res."""
def printRecibedMsg(msg):
    global zona_mensajes, usernameTx
    if zona_mensajes is None:
        return
    zona_mensajes.config(state='normal')
    zona_mensajes.tag_configure('left', justify='left')
    zona_mensajes.insert(tk.END, f"{usernameTx}: {msg}\n", 'left')
    zona_mensajes.yview(tk.END)
    zona_mensajes.config(state='disabled')


def get_user_chats():
    """Obté la llista de xats desats per a l'usuari actual."""
    url = f"{FIREBASE_URL}users/{username}/chats.json"
    resp = requests.get(url)
    if resp.status_code == 200 and resp.json():
        return resp.json()
    return []


def save_user_chats(chats_list):
    """Desa la llista de xats de l'usuari al Firebase."""
    url = f"{FIREBASE_URL}users/{username}/chats.json"
    resp = requests.put(url, json=chats_list)
    return resp.status_code == 200


def open_chat_with(contact):
    """El primer que fa és comprovar si un usuari està en la base de dades en cas que no, apareixerà un avís. 
    Si el contacte existeix, comprova si ja està en la llista de xats si aquesta està no fa res en cas que no estigui s'afegirà i quan s'entra dins de la conversació la finestra queda oculta
    i comença la funció "genApp"."""
    global usernameTx, public_nTX, public_eTX

    cond, public_nTX, public_eTX = findUserDB(contact)
    if not cond:
        messagebox.showerror("Error", f"Usuari '{contact}' no trobat.")
        return

    chats_list = get_user_chats()
    if contact not in chats_list:
        chats_list.append(contact)
        save_user_chats(chats_list)

    usernameTx = contact
    Windowsuser.withdraw()  # ocultar home
    genApp()  # abrir chat

def EnterChatUserNamePage():
    global Windowsuser
    """Crea una finestra que actua com "home" lloc on es troben les conversacions anteriors si es polsa sobre alguna comença la funció "open_chat_with", 
    on es pot afegir noves conversacions i té un scroll per poder baixar si tens diverses conversacions."""

    Windowsuser = tk.Tk()
    Windowsuser.title("Arcanum - Pàgina principal")
    Windowsuser.geometry("400x500")
    Windowsuser.resizable(False, False)
    Windowsuser.configure(bg=BG_COLOR)
    
    # Cargar logo
    logo_icon = carrgar_logo.get_logo_icon()
    if logo_icon:
        Windowsuser.iconphoto(False, logo_icon)

    #Frame principal per organitzar els elements
    main_frame = tk.Frame(Windowsuser, bg=BG_COLOR)
    main_frame.pack(fill=tk.BOTH, expand=True)

    # Frame per a la capçalera (logo + títol)
    header_frame = tk.Frame(main_frame, bg=BG_COLOR)
    header_frame.pack(pady=20, fill=tk.X)

    # Logo centrat
    logo_home = carrgar_logo.get_logo_icon_home_mod_color()
    if logo_home:
        logo_label = tk.Label(header_frame, 
                            image=logo_home, 
                            bg=BG_COLOR)
        logo_label.image = logo_home  # Mantener referencia
        logo_label.pack(pady=(0, 10))  # Espacio debajo del logo

    # Títol de benvinguda centrat
    tk.Label(header_frame,
            text=f"Arcanum\nBenvingut/da, {username}",
            font=("Helvetica", 18, "bold"),
            bg=BG_COLOR,
            fg=ACCENT_COLOR,
            justify=tk.CENTER).pack()

    #Llista de xats i botons
    chats_container = tk.Frame(main_frame, bg=BG_COLOR)
    chats_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

    # Canves i Scrollbar
    canvas = tk.Canvas(chats_container, bg=BG_COLOR, highlightthickness=0)
    scrollbar = tk.Scrollbar(chats_container, orient="vertical", command=canvas.yview)
    
    # Frame que contindrà els xats
    scroll_frame = tk.Frame(canvas, bg=BG_COLOR)
    
    # Configurar el sistema de scroll
    scroll_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(
            scrollregion=canvas.bbox("all"),
            width=e.width
        )
    )

    canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    # Funció per manejar el scroll amb roda del ratolí
    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    canvas.bind_all("<MouseWheel>", _on_mousewheel)

    # Variable para guardar xats
    chats = get_user_chats()

    def refrescar_lista_chats():
        # Netejar frame existent
        for widget in scroll_frame.winfo_children():
            widget.destroy()

        if chats:
            for chat in chats:
                frame_chat = tk.Frame(scroll_frame, bg=BG_COLOR)
                frame_chat.pack(fill=tk.X, pady=5, padx=5)
                # Botó contacte
                btn_chat = tk.Button(
                    frame_chat,
                    text=chat,
                    font=FONT_NORMAL,
                    bg=ACCENT_COLOR,
                    fg=BT_COLOR,
                    activebackground=BTN_HOVER,
                    relief=tk.FLAT,
                    anchor="w",
                    width=27,
                    padx=10,
                    command=lambda c=chat: open_chat_with(c)
                )
                btn_chat.pack(side=tk.LEFT, fill=tk.X, expand=True)
                # Botó Esborrat
                btn_borrar = tk.Button(
                    frame_chat,
                    text="🗑",
                    font=FONT_NORMAL,
                    bg="#e74c3c",
                    fg="white",
                    activebackground="#c0392b",
                    relief=tk.FLAT,
                    width=3,
                    command=lambda c=chat: borrar_conversacion(c)
                )
                btn_borrar.pack(side=tk.RIGHT, padx=(5, 0))
        else:
            tk.Label(
                scroll_frame,
                text="No hi ha cap xat obert",
                font=FONT_SMALL,
                bg=BG_COLOR,
                fg="#95a5a6"
            ).pack(pady=20)

    def borrar_conversacion(chat):
        if chat in chats:
            chats.remove(chat)
            save_user_chats(chats)
            refrescar_lista_chats()

    #Finestra on s'introdueix amb qui vols contactar, validació i agregació a la pantalla "home"(Funció: nuevo_chat + abrir_nuevo_chat).
    def nuevo_chat():
        ventana_nuevo = tk.Toplevel(Windowsuser)
        ventana_nuevo.title("Inicia un nou xat")
        ventana_nuevo.geometry("300x150")
        ventana_nuevo.configure(bg=BG_COLOR)
        
        if logo_icon:
            ventana_nuevo.iconphoto(False, logo_icon)

        tk.Label(
            ventana_nuevo,
            text="Nom del contacte:",
            bg=BG_COLOR,
            fg=FG_COLOR,
            font=FONT_NORMAL
        ).pack(pady=10)

        entrada_contacto = tk.Entry(
            ventana_nuevo,
            font=FONT_NORMAL,
            bg=ENTRY_BG,
            fg=FG_COLOR,
            insertbackground=FG_COLOR
        )
        entrada_contacto.pack(pady=5, fill=tk.X, padx=20)

        def abrir_nuevo_chat():
            contacto = entrada_contacto.get()
            if contacto and contacto not in chats:
                chats.append(contacto)
                save_user_chats(chats)
                refrescar_lista_chats()
                ventana_nuevo.destroy()
                open_chat_with(contacto)

        tk.Button(
            ventana_nuevo,
            text="Obrir Xat",
            command=abrir_nuevo_chat,
            bg=ACCENT_COLOR,
            fg=BT_COLOR,
            font=FONT_NORMAL,
            activebackground=BTN_HOVER,
            relief=tk.FLAT
        ).pack(pady=10)

    # Botó per a nou xat
    btn_nuevo_chat = tk.Button(
        main_frame,
        text="➕ Nou Xat",
        command=nuevo_chat,
        font=FONT_NORMAL,
        bg=ACCENT_COLOR,
        fg=BT_COLOR,
        activebackground=BTN_HOVER,
        relief=tk.FLAT
    )
    btn_nuevo_chat.pack(fill=tk.X, padx=20, pady=(0, 10))

    #Carregar llista inicial de xats
    refrescar_lista_chats()

    Windowsuser.mainloop()

def genApp():
    """La funció "genApp" s'encarrega de la finestra a dins dels xats, s'encarrega dels botons, fons, que passa en sortir d'una conversació,
    s'encarrega de carregar els xats anteriors, esborrar conversacions, guardar les conversacions... Es pot resumir en què aquesta funció és el cervell d'aquesta app."""
    global entrada_texto, zona_mensajes, ventana, usernameTx, username, priv_key

    # Finestra de a dins d'una conversació.
    ventana = tk.Toplevel()
    ventana.title("Xat Arcanum")
    ventana.geometry("600x600")
    ventana.resizable(False, False)
    ventana.configure(bg=BG_COLOR)
    # Cargar logo
    logo_icon = carrgar_logo.get_logo_icon()

    if logo_icon:
        ventana.iconphoto(False, logo_icon)

    def volver_a_home():
        """Tanca xat i torna al Home"""
        if saveChatLocal(zona_mensajes):
            ventana.destroy()
            Windowsuser.deiconify()

    # Configurar el tancament segur (tanca xat i torna a Home)
    ventana.protocol("WM_DELETE_WINDOW", volver_a_home)

    # Capçalera
    header = tk.Frame(ventana, bg=BT_COLOR, height=60)
    header.pack(fill=tk.X)

    # Botó tornar
    tk.Button(header,
              text="⬅ Tornar",
              command=volver_a_home,
              bg=BT_COLOR,
              fg=ACCENT_COLOR,
              font=FONT_NORMAL,
              activebackground=BTN_HOVER,
              relief=tk.FLAT).pack(side=tk.LEFT, padx=10)

    tk.Label(header, text=f"Xat amb {usernameTx}", font=FONT_TITLE,
             bg=BT_COLOR, fg=ACCENT_COLOR).pack(side=tk.LEFT, padx=20)

    # Frame principal
    main_frame = tk.Frame(ventana, bg=BG_COLOR)
    main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    #Àrea de missatges
    frame_mensajes = tk.Frame(main_frame, bg=TEXT_BG)
    frame_mensajes.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    zona_mensajes = scrolledtext.ScrolledText(
        frame_mensajes,
        wrap=tk.WORD,
        state='disabled',
        font=FONT_NORMAL,
        bg=TEXT_BG,
        fg=FG_COLOR,
        padx=10,
        pady=10,
        insertbackground=FG_COLOR
    )
    zona_mensajes.pack(fill=tk.BOTH, expand=True)

    # Configuració de tags
    zona_mensajes.tag_configure('right', justify='right', background=MSG_SENT_BG,
                                foreground=FG_COLOR, font=FONT_NORMAL,
                                lmargin1=50, lmargin2=10, rmargin=10,
                                spacing3=5)
    zona_mensajes.tag_configure('left', justify='left', background=MSG_RECEIVED_BG,
                                foreground=FG_COLOR, font=FONT_NORMAL,
                                lmargin1=10, lmargin2=10, rmargin=50,
                                spacing3=5)

    # Carregar xat anterior
    load_previous_chat(zona_mensajes, usernameTx, username, priv_key)

    frame_entrada = tk.Frame(main_frame, bg=BG_COLOR)
    frame_entrada.pack(fill=tk.X, pady=10)

    entrada_texto = tk.Entry(
        frame_entrada,
        font=FONT_NORMAL,
        bg=ENTRY_BG,
        fg=FG_COLOR,
        insertbackground=FG_COLOR,
        relief=tk.FLAT
    )
    entrada_texto.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=5)

    btn_enviar = tk.Button(
        frame_entrada,
        text="➤",
        command=envia_texto,
        bg=ACCENT_COLOR,
        fg=BT_COLOR,
        font=FONT_NORMAL,
        activebackground=BTN_HOVER,
        relief=tk.FLAT,
        borderwidth=0,
        width=3
    )
    btn_enviar.pack(side=tk.RIGHT, padx=5)

    #Botons inferiors
    frame_botones = tk.Frame(main_frame, bg=BG_COLOR)
    frame_botones.pack(fill=tk.X, pady=5)

    tk.Button(
        frame_botones,
        text="Esborrar missatges",
        command=borrar_mensajes,
        bg=ACCENT_COLOR,
        fg=BT_COLOR,
        font=FONT_SMALL,
        activebackground=BTN_HOVER,
        relief=tk.FLAT
    ).pack(side=tk.LEFT, padx=5)

    tk.Button(
        frame_botones,
        text="Enviar Imatge",
        command=importadorImagenesPage,
        bg=ACCENT_COLOR,
        fg=BT_COLOR,
        font=FONT_SMALL,
        activebackground=BTN_HOVER,
        relief=tk.FLAT
    ).pack(side=tk.LEFT, padx=5)

    entrada_texto.bind("<Return>", lambda event: envia_texto())

    # Guardado automático cada 30 segundos
    def auto_save():
        saveChatLocal(zona_mensajes)
        ventana.after(30000, auto_save)

    ventana.after(30000, auto_save)

    ventana.mainloop()

    #Cada 2 segon refresca la pantalla per si algun missatge ha sigut rebut.
def refresco_Pantalla():
    check_for_new_messages()
    threading.Timer(2.0, refresco_Pantalla).start()
# ==================================================================================================================================================== 
#=====================================================================================================================================================
#=====================================================================================================================================================
#=====================================================================================================================================================
#=====================================================================================================================================================
