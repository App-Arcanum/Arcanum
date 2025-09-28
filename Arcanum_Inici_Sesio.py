#Llibrerias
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
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
from getpass import getpass
import io
import carrgar_logo
import Arcanum_programa

username = None
priv_key = None

# Servidor Firebase on s'envien els misatges
FIREBASE_URL = "https://chatapp-91a1d-default-rtdb.europe-west1.firebasedatabase.app/"



""" Per començar amb una mica d'introducció es va crear una finestra "Avis" amb un text, una benvinguda a "Arcanum", introducció sobre i avantatges de "Arcanum". """

def mostrar_avis_inicial():
    """Per fer-ho es va crear una finestra amb nom "avis", aquesta amb un títol (Arcanum), amb una mida fixa de 600x750, fons de color fosc i en la part superior el logo Arcanum (el logo original)."""
    avis = tk.Tk()
    avis.title("Arcanum")
    avis.geometry("600x750")
    avis.resizable(False, False)
    avis.config(bg="#0A1C2B")  
    logo_icon = carrgar_logo.get_logo_icon()

    if logo_icon:
        avis.iconphoto(False, logo_icon)



    """ A la part superior del requadre va posar el logo de Arcanum (el de color cyan per qüestions estètiques) y al seu costat el títol."""
    header_frame = tk.Frame(avis, bg="#0A1C2B")
    header_frame.pack(pady=20, fill=tk.X)

    logo_home = carrgar_logo.get_logo_icon_home_mod_color()

    # Crear frame per al logo i títol
    logo_title_frame = tk.Frame(header_frame, bg="#0A1C2B")
    logo_title_frame.pack(side=tk.TOP, pady=10)

    # Mostrar logo 
    if logo_home:
        logo_label = tk.Label(logo_title_frame, 
                            image=logo_home, 
                            bg="#0A1C2B")
        logo_label.image = logo_home  
        logo_label.pack(side=tk.LEFT, padx=10)

    # Mostrar títol 
    title_label = tk.Label(logo_title_frame, 
                        text="Arcanum", 
                        font=("Courier", 36, "bold"), 
                        fg="#00E5FF", 
                        bg="#0A1C2B")
    title_label.pack(side=tk.LEFT)

    """Per posar el text d'introducció es va crear un contenidor amb una altra tonalitat per diferenciar-la del fons. On s'escriu el text d'introducció. 
    Dins d'aquest apartat també es fa ús d'un auxiliar que ens ajuda a posar vinyetés descriptives amb 
    (cada una com un Frame i Label amb text en negreta). I finalment es posa un text en cursiva estilo "eslògan"."""

    # Contenidor per al text
    text_container = tk.Frame(avis, bg="#172A3A", padx=20, pady=20)
    text_container.pack(fill=tk.BOTH, expand=True, padx=30, pady=20)
    
    # Text principal
    intro_text = """Arcanum és una aplicació de missatgeria dissenyada per garantir la màxima seguretat de les teves converses. Tots els missatges i imatges estan xifrats amb els algoritmes més avançats disponibles, assegurant que només tu i el/la destinatari/a en pugueu accedir."""
    intro_label = tk.Label(text_container, text=intro_text, wraplength=500, justify=tk.LEFT, font=("Courier", 12), bg="#172A3A", fg="#00E5FF")
    intro_label.pack(pady=(0, 20), anchor="w")

    # Funció auxiliar per a crear seccions de text
    def afegir_seccio(parent, text):
        seccio = tk.Frame(parent, bg="#172A3A")
        seccio.pack(fill=tk.X, pady=5, anchor="w")

        etiqueta = tk.Label(seccio, text=text, wraplength=500, justify=tk.LEFT, font=("Courier", 12, "bold"), bg="#172A3A", fg="#00E5FF")
        etiqueta.pack(pady=(0, 20), anchor="w")

    # Afegim les seccions de text
    afegir_seccio(text_container, "- Confidencialitat absoluta: cap tercer pot llegir les teves comunicacions sense el teu consentiment.")
    afegir_seccio(text_container, "- Xifratge avançat: dades i claus privades protegides i emmagatzemades localment.")
    afegir_seccio(text_container, "- Control total: pots eliminar qualsevol conversa de manera permanent i immediata.")
    
    # Últim paràgraf
    final_text = "Amb Arcanum, el teu món privat es manté privat."
    final_label = tk.Label(text_container, text=final_text, wraplength=500, justify=tk.LEFT, font=("Courier", 12, "italic"), bg="#172A3A", fg="#00E5FF")
    final_label.pack(pady=(20, 0), anchor="w")



    """A la part inferior de tot es crea un botó amb el text "Continuar" que al polsar-lo es destrueix la finestra i segueix directament l'app (es pot veure en la funció "programa")."""
    # Botó per continuar
    btn_frame = tk.Frame(avis, bg="#0A1C2B")
    btn_frame.pack(pady=(0, 20))
    
    continuar_btn = tk.Button(
        btn_frame, 
        text="Continuar", 
        command=avis.destroy,
        bg="#00E5FF",
        fg="#0A1C2B",
        font=("Courier", 14, "bold"),
        relief=tk.FLAT,
        padx=20,
        pady=5
    )
    continuar_btn.pack()
    #Creacio finestre avis
    avis.mainloop()


def crear_carpeta_claus():
    """Aquesta funció busca una carpeta al teu ordinador com "claus_privades" si no existeix la crea.(En aquesta carpeta es guardaren les claus )"""
    if not os.path.exists("claus_privades"):
        os.makedirs("claus_privades")


def usuari_existeix(username):
    """En aquest apartat s'envia una petició HTTP GET a un URL que va encaminada al nom d'usuari introduït anteriorment (en un altre punt del codi) si rep de resposta "200" de "resposta.json()" 
    això significa que és True (usuari existent) en cas contrari significa que no existeix l'usuari.
    Això serveix per validar si un usuari existeix en cas que existeixi no es deixarà fer un usuari amb el mateix no."""
    url = f"{FIREBASE_URL}users/{username}.json"
    resposta = requests.get(url)
    return resposta.status_code == 200 and resposta.json() is not None



def guardar_clau_privada(username, password, clau_privada):
    """En aquesta funció els paràmetres d'entrada principals són la clau privada de RSA que s'ha generat anteriorment i la contrasenya que es demana en la pantalla de registre o inici de sessió (password). 
    En aquest punt es crea un arxiu amb nom "{username}_clau_privada" amb format pem (format de text, amb una capçalera "-----BEGIN PRIVATE KEY-----") 
    i amb el estàndard de representació de claus PKCS8(Aquesta també àmplia la contrasenya per poder-la utilitzar en AES-256).
      En aquest arxiu es guarda la clau privada en xifrada amb AES-256 en Mode CBC 
    tot això ho fa la class "serialization.BestAvailableEncryption(password.encode())" si tot succeeix amb normalitat es retornarà "True" si hi ha algun problema retornarà "False"."""
    try:
        
        pem = clau_privada.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.BestAvailableEncryption(password.encode()))
       
        # Guardem en un fitxer
        ruta_fitxer = f"claus_privades/{username}_clau_privada.pem"
        with open(ruta_fitxer, "wb") as f:
            f.write(pem)
           
        return True
    except Exception as e:
        print(f"Error en guardar clau privada: {e}")
        return False



def carregar_clau_privada(username, password):
    """En aquesta funció s'obre l'arxiu on es guarda la clau privada. Com s'ha mencionat anteriorment aquest arxiu està xifrat en AES i
    per això es requereix introduir el "password" si és correcte es podrà entrar sense dificultats en cas contrari no es podrà, ja que en desxifrar no es podrà."""
    try:
        ruta_fitxer = f"claus_privades/{username}_clau_privada.pem"
        with open(ruta_fitxer, "rb") as f:
            clau_privada = serialization.load_pem_private_key(
                f.read(),
                password=password.encode(),
            )
        return clau_privada
    except Exception as e:
        print(f"Error en carregar clau privada: {e}")
        return None



def validar_contrasenya(password):
    """Valida que la contrasenya tingui 8 caràcters"""
    return len(password) >= 8




def genUser(username, password):
    """Quan es registra un usuari el primer que es fa és demanar el username i el password. 
    Després es genera una clau privada i una clau pública de RSA de 2048 bits (molt segur). I els valors e i n es guarden en forma de text,
    ja que després s'enviaran al servidor.  Després es fa una petició HTTP PUT a l'URL "FIREBASE_URL/users/<username>.json" amb les dades e i n en forma de string.
    Si la petició ha estat correcta com a resposa es rebra :
    status_code == 200. Quan s'ha confirmat es guarda la clau localment "guardar_clau_privada(username, password, private_key)"."""
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()

    public_numbers = public_key.public_numbers()
    n = public_numbers.n
    e = public_numbers.e

    user_data = {
        "public_key_n": str(n),
        "public_key_e": str(e)
    }

    resposta = requests.put(f"{FIREBASE_URL}users/{username}.json", json=user_data)

    if resposta.status_code == 200:
        if guardar_clau_privada(username, password, private_key):
            return private_key
    else:
        print("Error en crear usuari:", resposta.text)
        return None

def program():
    
    global username,priv_key, Windowsuser
    #Avis de entrada
    mostrar_avis_inicial()
    # Creem carpeta per claus si no existeix
    crear_carpeta_claus()
   
    # Finestra d'inici de sessió/registre
    if not finestra_login():
        return
    
    # Continuem amb el xat
    Arcanum_programa.transferUserName(username)
    Arcanum_programa.transferPrivKey(priv_key)
    Arcanum_programa.refresco_Pantalla()
    Arcanum_programa.EnterChatUserNamePage()
    


""""Es crea la finestra on es registra i s'inicia sessió, se segueix un poasses similar a la finestra d'avis, es creen botons,
es posen els logos de Arcanum, es posen alguns textos. A més s'introdueix caixes on és s'introdueix el password i el username. """
def finestra_login():
    global username, priv_key, Windowsuser
   
    def intentar_registre():
        #Posa el teu username i password
        nou_usuari = entrada_usuari.get()
        password = entrada_password.get()
       

        """En cas que l'usuari no introdueixi la contrasenya o l'usuari, password mas curt o si ja existeix l'usuari se li indicarà."""
        if not nou_usuari or not password:
            etiqueta_error.config(text="És obligatori introduir l’usuari i la contrasenya.", fg="red")
            return
        if not validar_contrasenya(password):
            etiqueta_error.config(text="La contrasenya ha de contenir com a mínim vuit caràcters.", fg="red")
            return
        if usuari_existeix(nou_usuari):
            etiqueta_error.config(text="Aquest nom d’usuari ja està en ús.", fg="red")
            return
           
        # Creem nou usuari
        clau_privada = genUser(nou_usuari, password)
        if clau_privada:
            global username, priv_key
            username = nou_usuari
            priv_key = clau_privada
            Windowsuser.destroy()
        else:
            etiqueta_error.config(text="Error en la creació de l’usuari.", fg="red")

    def intentar_login():
        #Posa el teu username i password
        usuari = entrada_usuari.get()
        password = entrada_password.get()
       
        """En cas que l'usuari no introdueixi la contrasenya o l'usuari,el password no coincideix o si el nom d'usuari no està registrat se li indicarà a l'usuari."""
        if not usuari or not password:
            etiqueta_error.config(text="És obligatori introduir l’usuari i la contrasenya.", fg="red")
            return  
        if not usuari_existeix(usuari):
            etiqueta_error.config(text="L’usuari indicat no consta registrat.", fg="red")
            return
           
        # Carreguem clau privada
        clau_privada = carregar_clau_privada(usuari, password)
        if clau_privada:
            global username, priv_key
            username = usuari
            priv_key = clau_privada
            Windowsuser.destroy()
        else:
            etiqueta_error.config(text="Contrasenya incorrecta o error en la càrrega de la clau.", fg="red")

    #Creació de la finestre
    Windowsuser = tk.Tk()
    Windowsuser.title("Inici de sessió-Arcanum")
    Windowsuser.resizable(False, False)
    Windowsuser.geometry("500x500")


    # Frame principal para organizar los elementos
    main_frame = tk.Frame(Windowsuser, bg="#0A1C2B")
    main_frame.pack(fill=tk.BOTH, expand=True)


    # Frame per al encapçalament (logo + títol)
    header_frame = tk.Frame(main_frame, bg="#0A1C2B")
    header_frame.pack(pady=20, fill=tk.X)

    # Logo (esquerra) i títol (dreta)
    logo_home = carrgar_logo.get_logo_icon_home_mod_color()

    # Crear frame per al logo i títol
    logo_title_frame = tk.Frame(header_frame, bg="#0A1C2B")
    logo_title_frame.pack(side=tk.TOP, pady=10)

    # Mostrar logo
    if logo_home:
        logo_label = tk.Label(logo_title_frame, 
                            image=logo_home, 
                            bg="#0A1C2B")
        logo_label.image = logo_home  
        logo_label.pack(side=tk.LEFT, padx=10)

    # Mostrar títol
    title_label = tk.Label(logo_title_frame, 
                        text="Arcanum", 
                        font=("Courier", 36, "bold"), 
                        fg="#00E5FF", 
                        bg="#0A1C2B")
    title_label.pack(side=tk.LEFT)


    tk.Label(header_frame,
            text=f"Inicia Sessió o Registrat",
            font=("Courier", 18, "bold"),
            bg="#0A1C2B",
            fg="#00E5FF",
            justify=tk.CENTER).pack()

    # Logo part superior
    logo_icon = carrgar_logo.get_logo_icon()

    if logo_icon:
        Windowsuser.iconphoto(False, logo_icon)
   
    marc = tk.Frame(Windowsuser, padx=25, pady=20, bg="#0A1C2B")
    marc.pack(expand=True, fill=tk.BOTH)
    #Textos amb variables de font, color,mida...
    tk.Label(marc, text="Nom d'Usuari", font=("Courier", 12), bg="#0A1C2B", fg="#00E5FF").pack(pady=(10, 0))
    entrada_usuari = tk.Entry(marc, font=("Courier", 12), bg="#172A3A", fg="#ecf0f1", insertbackground="#ecf0f1")
    entrada_usuari.pack(fill=tk.X, pady=5)

    tk.Label(marc, text="Contrasenya", font=("Courier", 12), bg="#0A1C2B", fg="#00E5FF").pack(pady=(10, 0))
    entrada_password = tk.Entry(marc, show="*", font=("Courier", 12), bg="#172A3A", fg="#ecf0f1", insertbackground="#ecf0f1")
    entrada_password.pack(fill=tk.X, pady=5)

    etiqueta_error = tk.Label(marc, text="", font=("Courier", 10), bg="#0A1C2B")
    etiqueta_error.pack(pady=10)

    marc_botons = tk.Frame(marc, bg="#0A1C2B")
    marc_botons.pack(pady=10)
   
    tk.Button(
        marc_botons,
        text="Registrar-se",
        command=intentar_registre,
        bg="#00E5FF",
        fg="#0A1C2B",
        font=("Courier", 12),
        width=15,
        relief=tk.FLAT,
        activebackground="#2980b9"
    ).pack(side=tk.LEFT, padx=5)

    tk.Button(
        marc_botons,
        text="Iniciar Sessió",
        command=intentar_login,
        bg="#00E5FF",
        fg="#0A1C2B",
        font=("Courier", 12),
        width=15,
        relief=tk.FLAT,
        activebackground="#2980b9"
    ).pack(side=tk.RIGHT, padx=5)

    tk.Label(
        marc,
        text="* La teva clau s’encriptarà i es desarà localment.",
        font=("Courier", 10),
        justify=tk.LEFT,
        fg="#95a5a6",
        bg="#0A1C2B"
    ).pack(pady=(15, 0))
   
    Windowsuser.mainloop()
  
    return username is not None

def main():
    program()

if __name__ == "__main__":
    main()