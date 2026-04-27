import streamlit as st
import requests
import json
from io import BytesIO
import xml.etree.ElementTree as ET

# ==========================================
# Secrets
# ==========================================

BASE_URL = st.secrets["NEXTCLOUD_BASE"]
USERNAME = st.secrets["USERNAME"]
PASSWORD = st.secrets["PASSWORD"]

ROOT_FOLDER = "Courses"

session = requests.Session()
session.auth = (USERNAME, PASSWORD)


# ==========================================
# Hilfsfunktionen
# ==========================================

def webdav_url(path):
    return f"{BASE_URL}/{path}"


# ------------------------------------------
# Ordner erstellen
# ------------------------------------------

def create_folder(path):

    r = requests.request(
        "MKCOL",
        webdav_url(path),
        auth=(USERNAME,PASSWORD)
    )

    return r.status_code in [201,405]


# ------------------------------------------
# Datei hochladen
# ------------------------------------------

def upload_file(path, content):

    r = session.put(
        webdav_url(path),
        data=content
    )

    return r.status_code in [
        200,
        201,
        204
    ]


# ------------------------------------------
# Datei laden
# ------------------------------------------

def read_file(path):

    r = session.get(
        webdav_url(path)
    )

    if r.status_code == 200:
        return r.text

    return None


# ------------------------------------------
# Verzeichnisse auflisten (PROPFIND)
# ------------------------------------------

def list_directory(path):

    headers = {
      "Depth":"1"
    }

    r = requests.request(
        "PROPFIND",
        webdav_url(path),
        headers=headers,
        auth=(USERNAME,PASSWORD)
    )

    items=[]

    if r.status_code in [207]:

        root=ET.fromstring(r.text)

        for href in root.iter():
            if "href" in href.tag:

                val=href.text

                if val and val.rstrip("/").split("/")[-1]:
                    items.append(
                        val.rstrip("/").split("/")[-1]
                    )

    items=list(
      dict.fromkeys(items)
    )

    if path.split("/")[-1] in items:
        items.remove(
            path.split("/")[-1]
        )

    return items


# ==========================================
# Root sicherstellen
# ==========================================

create_folder(
    ROOT_FOLDER
)


# ==========================================
# Streamlit
# ==========================================

st.set_page_config(
    page_title="Kurs Manager",
    layout="wide"
)

st.title(
 "📚 Studien Kurs Manager"
)

st.write(
"""
Kurse werden direkt in Nextcloud gespeichert.
"""
)


# ==========================================
# Sidebar Kurse
# ==========================================

st.sidebar.header(
    "Meine Kurse"
)

courses = list_directory(
    ROOT_FOLDER
)

selected_course = st.sidebar.selectbox(
    "Kurs wählen",
    ["-- Neuer Kurs --"]+courses
)


# ==========================================
# Neuer Kurs erstellen
# ==========================================

if selected_course=="-- Neuer Kurs --":

    st.subheader(
      "➕ Neues Modul anlegen"
    )

    course_name = st.text_input(
      "Kursname"
    )

    description = st.text_area(
      "Beschreibung"
    )

    semester = st.text_input(
      "Semester"
    )


    if st.button(
       "Kurs erstellen"
    ):

        if not course_name:
            st.warning(
              "Name fehlt."
            )
            st.stop()


        base=f"{ROOT_FOLDER}/{course_name}"

        folders=[
         "",
         "Vorlesungen",
         "Übungen",
         "Notizen",
         "Abgaben"
        ]

        for f in folders:

            if f:
                create_folder(
                  f"{base}/{f}"
                )
            else:
                create_folder(
                   base
                )


        meta = {

            "name":course_name,
            "beschreibung":description,
            "semester":semester

        }

        upload_file(
          f"{base}/course_info.json",
          json.dumps(
             meta,
             indent=2
          ).encode()
        )

        st.success(
         "Kurs angelegt."
        )

        st.rerun()


# ==========================================
# Kursansicht
# ==========================================

else:

    base=f"{ROOT_FOLDER}/{selected_course}"

    st.header(
      f"📘 {selected_course}"
    )


    # ----------------------
    # Kursinfos laden
    # ----------------------

    info=read_file(
       f"{base}/course_info.json"
    )

    if info:

        meta=json.loads(
           info
        )

        st.write(
         f"**Beschreibung:** {meta.get('beschreibung','')}"
        )

        st.write(
         f"**Semester:** {meta.get('semester','')}"
        )


    # ----------------------
    # Dateien je Unterordner
    # ----------------------

    sections=[
      "Vorlesungen",
      "Übungen",
      "Notizen",
      "Abgaben"
    ]


    for sec in sections:

        with st.expander(
           f"📂 {sec}"
        ):

            files=list_directory(
               f"{base}/{sec}"
            )

            if files:

                for f in files:
                    st.write(
                      "•",
                      f
                    )

            else:
                st.info(
                   "leer"
                )


            uploaded=st.file_uploader(
               f"Datei zu {sec} hochladen",
               key=sec
            )

            if uploaded:

                if st.button(
                  f"Upload {sec}",
                  key=f"btn{sec}"
                ):

                    ok=upload_file(
                     f"{base}/{sec}/{uploaded.name}",
                     uploaded.getvalue()
                    )

                    if ok:
                        st.success(
                           "Datei hochgeladen."
                        )
                        st.rerun()


# ==========================================
# Übersicht Dashboard
# ==========================================

st.divider()

st.subheader(
 "📊 Übersicht"
)

st.metric(
 "Anzahl Kurse",
 len(courses)
)

