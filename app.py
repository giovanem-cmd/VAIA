import os
import time
import requests
import streamlit as st
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    st.error("Erro: GEMINI_API_KEY não encontrada. Verifique seu arquivo .env.")
    st.stop()

client = genai.Client(api_key=api_key)

st.set_page_config(page_title="Analisador de Vídeos", page_icon="🎥")

st.title("🎥 Analisador de Vídeos com IA")
st.write("Cole o link público do vídeo para analisar CTA, datas, local e persuasão.")

video_url = st.text_input("Link público do vídeo:")


def analisar_com_retry(uploaded_video, prompt):
    max_tentativas = 5

    for tentativa in range(1, max_tentativas + 1):
        try:
            result = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[uploaded_video, prompt]
            )
            return result

        except Exception as e:
            erro = str(e)

            if "503" in erro or "UNAVAILABLE" in erro:
                st.warning(
                    f"Gemini está sobrecarregado. Tentando novamente "
                    f"({tentativa}/{max_tentativas})..."
                )
                time.sleep(10)
            else:
                raise e

    raise Exception("Gemini continuou indisponível após várias tentativas. Tente novamente mais tarde.")


if st.button("Analisar vídeo"):
    if not video_url:
        st.warning("Cole um link de vídeo primeiro.")
    else:
        video_path = "video_temp.mp4"

        try:
            with st.spinner("Baixando vídeo..."):
                response = requests.get(video_url, stream=True, timeout=60)

                if response.status_code != 200:
                    st.error(f"Erro ao baixar vídeo. Status: {response.status_code}")
                    st.stop()

                with open(video_path, "wb") as file:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            file.write(chunk)

            with st.spinner("Enviando e processando no Gemini..."):
                uploaded_video = client.files.upload(file=video_path)

                while uploaded_video.state.name != "ACTIVE":
                    time.sleep(5)
                    uploaded_video = client.files.get(name=uploaded_video.name)

            prompt = """
Você é um agente avaliador de vídeos de marketing.

Analise o vídeo considerando:
- falas
- áudio
- textos visuais na tela
- elementos visuais

Verifique:

1. O vídeo menciona algum evento ou deixa claro que é presencial?
2. Existe CTA falado ou visual?
3. Existem datas faladas ou visuais?
4. Existe menção de local/endereço?
5. O vídeo é persuasivo?
6. Dê uma nota geral de 0 a 10.

Sempre que identificar data, local, CTA ou menção de evento/presencial, informe o momento aproximado do vídeo no formato mm:ss.

Responda neste formato:

Evento/presencial: sim/não/parcial
Momento:
Detalhes:

CTA: sim/não/parcial
Momento:
Detalhes:

Datas: sim/não/parcial
Momento:
Detalhes:

Local/endereço: sim/não/parcial
Momento:
Detalhes:

Persuasivo: sim/não/parcial
Detalhes:

Nota geral:

Observações finais:
"""

            with st.spinner("Analisando vídeo..."):
                result = analisar_com_retry(uploaded_video, prompt)

            st.success("Análise concluída!")
            st.markdown("## Resultado")
            st.write(result.text)

        except Exception as e:
            st.error("Ocorreu um erro:")
            st.code(str(e))

        finally:
            if os.path.exists(video_path):
                os.remove(video_path)