import feedparser
import json
import os
import yt_dlp
import requests
from discord.ext import tasks
import discord
from discord import user, member, channel
from discord.ext import commands
from discord import app_commands
import logging


from discord.types import embed
from dotenv import load_dotenv
import os
import asyncio
import webserver
import urllib.parse
import json

load_dotenv()

YOUTUBE_CHANNEL_ID = "UCWQemY3p_IaBQCptqC1ZIIg"
DISCORD_CHANNEL_ID = 1514142759454507028

TWITCH_CHANNEL_ID = 1514142834142351440
TWITCH_CLIENT_ID = os.getenv("TWITCH_CLIENT_ID")
TWITCH_CLIENT_SECRET = os.getenv("TWITCH_CLIENT_SECRET")
TWITCH_USERNAME = os.getenv("TWITCH_USERNAME")

token = os.getenv("DISCORD_TOKEN")

TWITCH_ACCESS_TOKEN = None


def obter_token_twitch():
    global TWITCH_ACCESS_TOKEN

    try:
        resposta = requests.post(
            "https://id.twitch.tv/oauth2/token",
            params={
                "client_id": TWITCH_CLIENT_ID,
                "client_secret": TWITCH_CLIENT_SECRET,
                "grant_type": "client_credentials"
            },
            timeout=15
        )

        if resposta.status_code != 200:
            print("ERRO AO PEGAR TOKEN DA TWITCH:", resposta.text)
            return None

        dados = resposta.json()
        TWITCH_ACCESS_TOKEN = dados["access_token"]

        print("Token da Twitch obtido com sucesso!")
        return TWITCH_ACCESS_TOKEN

    except Exception as erro:
        print("ERRO AO CONECTAR COM A TWITCH:", erro)
        return None

def buscar_stream_twitch():
    global TWITCH_ACCESS_TOKEN

    if not TWITCH_ACCESS_TOKEN:
        if not obter_token_twitch():
            return None

    headers = {
        "Client-Id": TWITCH_CLIENT_ID,
        "Authorization": f"Bearer {TWITCH_ACCESS_TOKEN}"
    }

    try:
        resposta = requests.get(
            "https://api.twitch.tv/helix/streams",
            headers=headers,
            params={
                "user_login": TWITCH_USERNAME
            },
            timeout=15
        )

        if resposta.status_code == 401:
            TWITCH_ACCESS_TOKEN = None

            if not obter_token_twitch():
                return None

            headers["Authorization"] = f"Bearer {TWITCH_ACCESS_TOKEN}"

            resposta = requests.get(
                "https://api.twitch.tv/helix/streams",
                headers=headers,
                params={
                    "user_login": TWITCH_USERNAME
                },
                timeout=15
            )

        if resposta.status_code != 200:
            print("ERRO NA API DA TWITCH:", resposta.text)
            return None

        dados = resposta.json()

        if not dados.get("data"):
            return None

        stream = dados["data"][0]

        return {
            "id": stream["id"],
            "titulo": stream["title"],
            "jogo": stream["game_name"],
            "thumbnail": stream["thumbnail_url"].replace(
                "{width}", "1280"
            ).replace(
                "{height}", "720"
            ),
            "link": f"https://www.twitch.tv/{TWITCH_USERNAME}"
        }

    except Exception as erro:
        print("ERRO AO BUSCAR STREAM DA TWITCH:", erro)
        return None

@tasks.loop(minutes=1)
async def verificar_twitch():
    stream = buscar_stream_twitch()

    print("TWITCH:", stream)

    if stream is None:
        return

    # Se ainda não temos um arquivo, cria
    try:
        with open("ultima_stream.json", "r") as arquivo:
            ultima_stream = json.load(arquivo)
    except (FileNotFoundError, json.JSONDecodeError):
        ultima_stream = {"id": None}

    # Já avisamos dessa live
    if ultima_stream.get("id") == stream["id"]:
        return

    canal = bot.get_channel(TWITCH_CHANNEL_ID)

    if canal is None:
        print("ERRO: canal da Twitch não encontrado no Discord.")
        return

    embed = discord.Embed(
        title="Haiko está ao vivo na Twitch!",
        description=(
            f"**{stream['titulo']}**\n\n"
            f"Jogando: **{stream['jogo']}**\n\n"
            f"[Assistir na Twitch]({stream['link']})"
        ),
        color=0xbc69b3
    )

    embed.set_image(
        url="https://cdn.discordapp.com/attachments/1514137161480536184/1556877644967182407/2321312.png?backend=b2&ex=6ac5c2cb&is=6ac4714b&hm=0fcb44d6279c262d940d78a22297681ce5ea3b46b6fee6054ece9d1a8e37ca54&"
    )

    await canal.send(
        content="<@&1556866538215313518>",
        embed=embed,
        allowed_mentions=discord.AllowedMentions(roles=True)
    )

    with open("ultima_stream.json", "w") as arquivo:
        json.dump({"id": stream["id"]}, arquivo)

    print("Notificação da Twitch enviada!")


@verificar_twitch.before_loop
async def antes_verificar_twitch():
    await bot.wait_until_ready()

handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='+', intents=intents)

@bot.event #Notificação de Pronto
async def on_ready():
    await bot.change_presence(
        status=discord.Status.online,
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="https://www.youtube.com/@haikofeioso"
        )
    )
    await bot.tree.sync()
    channel = bot.get_channel(1514400936024473610)
    embed = discord.Embed(
        title="Acordei",
        description= f"[+] Olá! Sou o **Bito** \ne estou pronto para uso!",
        color=0xbc69b3
    )
    embed.set_thumbnail(url="https://cdn.discordapp.com/attachments/1514137161480536184/1514402692552986624/bito1.png?ex=6a2b3cea&is=6a29eb6a&hm=511606281ea458ca06492de4dde6b215000c6c36e01f38301eeef1e54123fa6c&")
    await channel.send(embed=embed, delete_after=120)

    video_atual = buscar_video_novo()

    if video_atual:
        with open("ultimo_video.json", "w", encoding="utf-8") as f:
            json.dump(
                {"video_id": video_atual["id"]},
                f,
                ensure_ascii=False,
                indent=4
            )

        print("Vídeo atual do YouTube registrado:", video_atual["titulo"])

    if not verificar_youtube.is_running():
        verificar_youtube.start()

    if not verificar_twitch.is_running():
        verificar_twitch.start()

@bot.event #Entrada
async def on_member_join(member):
    regras = bot.get_channel(1514133220348924014)
    cargos = bot.get_channel(1514133988149559316)
    avisos = bot.get_channel(1514134038237941890)
    channel = bot.get_channel(1514139095993942097)
    cargo = member.guild.get_role(1514138638164820118)

    if cargo:
        await member.add_roles(cargo)

    embed = discord.Embed(
        title="Boas Vindas",
        description= (f"Olá, '{member.display_name}', te damos boas vindas ao servidor do Haiko! \n Recomendamos que dê uma passada em alguns dos nossos **Canais Importantes** abaixo!"),
        color=0xbc69b3
    )
    embed.set_thumbnail(url="https://cdn.discordapp.com/attachments/1514137161480536184/1514137364942032896/oii.png?ex=6a2a45cf&is=6a28f44f&hm=fdca4a06c8a6064dbd317d9df7028e138df9003533cae4482a257145fcdd8441&")
    embed.add_field(
        name="Canais Importantes",
        value=f"{avisos.mention} — Avisos do Servidor \n {regras.mention} — Regras da Comunidade \n {cargos.mention} — Cargos Coloridos Para Customização",
        inline=False
    )
    embed.set_footer(text=f"Espero que se divirta por aqui!")
    await channel.send(
    f"-# {member.mention}",
        embed=embed)

@bot.event #Saída
async def on_member_remove(member):
    channel = bot.get_channel(1514142668509413436)
    embed = discord.Embed(
        title="Saída",
        description= (f"*Menção*: {member.mention}\n *User*: {member.name}\n *Nome*: {member.display_name}\n *ID*: {member.id}"),
        color=0xd13d5f
    )
    await channel.send(embed=embed)

CARGOS = {
    "🍎": 1514292918444228729,
    "🍊": 1514294053083287772,
    "🍋": 1514293940742787132,
    "🍋‍🟩": 1514293872627548180,
    "🌊": 1514293999043739729,
    "🧶": 1514293828067000545,
    "🪻": 1514293904797864128,
    "🌸": 1514293971260801024
}

MESSAGE_ID = None

@bot.command() #Cores
async def cores(ctx):
    if ctx.channel.id != 1514133988149559316:
        await ctx.message.delete()
        return

    await ctx.message.delete()

    vermelho = ctx.guild.get_role(1514292918444228729)
    laranja = ctx.guild.get_role(1514294053083287772)
    amarelo = ctx.guild.get_role(1514293940742787132)
    verde = ctx.guild.get_role(1514293872627548180)
    ciano = ctx.guild.get_role(1514293999043739729)
    azul = ctx.guild.get_role(1514293828067000545)
    roxo = ctx.guild.get_role(1514293904797864128)
    rosa = ctx.guild.get_role(1514293971260801024)

    embed = discord.Embed(
        title="Cores",
        description=(
            "Olá! Aqui você pode escolher cargos de cores que mais encaixam com você!\n"
            "Temos as seguintes cores:"
        ),
        color=0xbc69b3
    )

    embed.add_field(
        name="Cores",
        value=(
            f"🍎 — {vermelho.mention}\n"
            f"🍊 — {laranja.mention}\n"
            f"🍋 — {amarelo.mention}\n"
            f"🍋‍🟩 — {verde.mention}\n"
            f"🌊 — {ciano.mention}\n"
            f"🧶 — {azul.mention}\n"
            f"🪻 — {roxo.mention}\n"
            f"🌸 — {rosa.mention}"
        ),
        inline=False
    )

    embed.set_footer(text="Reaja com os emojis para pegar os cargos!")

    msg = await ctx.send(embed=embed)

    for emoji in CARGOS:
        await msg.add_reaction(emoji)

    global MESSAGE_ID
    MESSAGE_ID = msg.id


@bot.event #Reação Adicionada
async def on_raw_reaction_add(payload):
    if payload.user_id == bot.user.id:
        return

    if payload.message_id != MESSAGE_ID:
        return

    emoji = str(payload.emoji)

    if emoji not in CARGOS:
        return

    guild = bot.get_guild(payload.guild_id)
    member = await guild.fetch_member(payload.user_id)

    cargo = guild.get_role(CARGOS[emoji])

    if cargo:
        await member.add_roles(cargo)


@bot.event #Reação Removida
async def on_raw_reaction_remove(payload):
    if payload.message_id != MESSAGE_ID:
        return

    emoji = str(payload.emoji)

    if emoji not in CARGOS:
        return

    guild = bot.get_guild(payload.guild_id)
    member = await guild.fetch_member(payload.user_id)

    cargo = guild.get_role(CARGOS[emoji])

    if cargo:
        await member.remove_roles(cargo)

@bot.command() #Regras
async def regras(ctx):
    if ctx.channel.id != 1514133220348924014:
        await ctx.message.delete()
        return
    await ctx.message.delete()
    embed = discord.Embed(
        title="Regras de Convivência",
        description="A iniciativa é manter um ambiente tranquilo e agradável para todos!",
        color=0xbc69b3
    )
    embed.add_field(
        name= "1. Respeito acima de tudo:",
        value= "Não toleramos ofensas gratuitas, preconceito, bullying ou brigas pessoais. Discussões podem acontecer, mas sem virar ataque pessoal.",
        inline= False
    )
    embed.add_field(
        name= "2. Nada de spam ou flood:",
        value= "Evite mandar mensagens repetidamente ou flood de emojis/mensagens desnecessárias.",
        inline= False
    )
    embed.add_field(
        name= "3. Sem conteúdo pesado ou impróprio",
        value= "Nada de gore, pornografia, conteúdo extremamente violento ou coisas ilegais.",
        inline= False
    )
    embed.add_field(
        name= "4. Use os canais corretamente",
        value= "Cada canal existe com um propósito. Tente manter as conversas organizadas em cada canal!.",
        inline= False
    )
    embed.add_field(
        name= "5. Nada de divulgação sem permissão",
        value= "Não divulgue outros servidores, siga as regras do canal de divulgação corretamente.",
        inline= False
    )
    embed.add_field(
        name="6. Respeito à equipe",
        value="Decisões da equipe devem ser respeitadas. Se discordar, fale no canal ou em uma DM apropriada.",
        inline=False
    )
    embed.add_field(
        name="7. Sem fake ou troll excessivo",
        value="Não se passar por outros membros ou staff pra causar confusão. Caso ocorra, resultará em punição.",
        inline=False
    )
    embed.add_field(
        name="8. Evite drama",
        value="Problemas pessoais ou tretas devem ser resolvidos em privado, não dentro do servidor.",
        inline=False
    )
    embed.add_field(
        name="9. Senso Comum",
        value="Se algo não estiver nas regras, use o bom senso, se parece errado, provavelmente não é permitido.",
        inline=False
    )
    embed.add_field(
        name="",
        value="",
        inline=False
    )

    embed.set_footer(text=f"Siga as regras para uma boa convivência!")
    embed.set_thumbnail(url="https://cdn.discordapp.com/attachments/1514137161480536184/1514345194798190764/regras.png?ex=6a2b075d&is=6a29b5dd&hm=e456001f2c2904ee0b82168f20c60da7bbb1d0b77299f6b1940d68bdb79219af&")
    await ctx.send(embed=embed)

MODERACAO = [
        1514101020047970356, # Haiko
        1514101388869763152 # Adms
    ]

@bot.command() #Trancar Canal
async def lock(ctx):
    if not any(role.id in MODERACAO for role in ctx.author.roles):
        await ctx.message.delete()
        return
    await ctx.message.delete()
    await ctx.channel.set_permissions(
        ctx.guild.default_role,
        send_messages=False,
    )
    await ctx.send(f"> -# Este canal foi bloqueado por {ctx.author.display_name}.", delete_after=3)

@bot.command() #Destrancar Canal
async def unlock(ctx):
    if not any(role.id in MODERACAO for role in ctx.author.roles):
        await ctx.message.delete()
        return
    await ctx.message.delete()
    await ctx.channel.set_permissions(
        ctx.guild.default_role,
        send_messages=True,
    )
    await ctx.send(f"> -# Este canal foi desbloqueado por {ctx.author.display_name}.", delete_after=3)

@bot.command() #Emoji (+)
async def emoji(ctx, emoji: str):
    await ctx.message.delete()
    embed = discord.Embed(title="Emoji Image", color=0xbc69b3)

    try:
        if emoji.startswith("<") and emoji.endswith(">"):
            emoji_id = int(emoji.split(":")[-1][:-1])
            animated = emoji.startswith("<a:")

            ext = "gif" if animated else "png"
            url = f"https://cdn.discordapp.com/emojis/{emoji_id}.{ext}"

            embed.set_image(url=url)

        else:
            codepoints = "-".join(f"{ord(c):x}" for c in emoji)

            url = f"https://cdn.jsdelivr.net/gh/twitter/twemoji@latest/assets/72x72/{codepoints}.png"

            embed.set_image(url=url)
        await ctx.send(embed=embed)

    except Exception as e:
        await ctx.send(f"Erro ao processar emoji: {e}")

@app_commands.allowed_contexts(
    guilds=True,
    dms=True,
    private_channels=True
)
@app_commands.allowed_installs(
    guilds=True,
    users=True
)
@bot.tree.command(name="emoji", description="Mostra a imagem de um emoji") #Emoji (/)
@app_commands.describe(emoji="Emoji que você quer ver")
async def emoji(interaction: discord.Interaction, emoji: str):

    embed = discord.Embed(title="Emoji Image", color=0xbc69b3)

    try:
        if emoji.startswith("<") and emoji.endswith(">"):
            emoji_id = int(emoji.split(":")[-1][:-1])
            animated = emoji.startswith("<a:")

            ext = "gif" if animated else "png"
            url = f"https://cdn.discordapp.com/emojis/{emoji_id}.{ext}"

            embed.set_image(url=url)

        else:
            codepoints = "-".join(f"{ord(c):x}" for c in emoji)

            url = f"https://cdn.jsdelivr.net/gh/twitter/twemoji@latest/assets/72x72/{codepoints}.png"

            embed.set_image(url=url)

        await interaction.response.send_message(embed=embed)

    except Exception as e:
        await interaction.response.send_message(
            f"Erro ao processar emoji: {e}",
            ephemeral=True
        )

def buscar_video_novo():
    url_canal = "https://www.youtube.com/@haikofeioso/videos"

    opcoes = {
        "quiet": True,
        "no_warnings": False,
        "extract_flat": True,
        "playlistend": 10,
        "skip_download": True,
        "ignoreerrors": True,
    }

    try:
        print("Buscando vídeos no YouTube...")

        with yt_dlp.YoutubeDL(opcoes) as ydl:
            informacoes = ydl.extract_info(
                url_canal,
                download=False
            )

        if not informacoes:
            print("Nenhuma informação retornada.")
            return None

        videos = informacoes.get("entries", [])

        for video in videos:
            if not video:
                continue

            video_id = video.get("id")

            if not video_id:
                continue

            link = f"https://www.youtube.com/watch?v={video_id}"

            url_oembed = (
                "https://www.youtube.com/oembed"
                f"?url={link}&format=json"
            )

            titulo = video.get("title", "Vídeo novo")

            try:
                resposta = requests.get(
                    url_oembed,
                    timeout=15
                )

                if resposta.status_code == 200:
                    dados_oembed = resposta.json()
                    titulo = dados_oembed.get("title", titulo)

            except Exception as erro:
                print("Erro ao buscar título original:", erro)

            print("TÍTULO FINAL:", titulo)
            print("LINK:", link)

            return {
                "id": video_id,
                "titulo": titulo,
                "link": link,
                "thumbnail": (
                    f"https://i.ytimg.com/vi/"
                    f"{video_id}/maxresdefault.jpg"
                )
            }

        print("Nenhum vídeo válido encontrado.")
        return None

    except Exception as erro:
        print("ERRO NO YOUTUBE:", repr(erro))
        return None


@tasks.loop(minutes=1)
async def verificar_youtube():
    canal = bot.get_channel(DISCORD_CHANNEL_ID)

    if canal is None:
        print("Canal do Discord não encontrado.")
        return

    video = buscar_video_novo()

    if video is None:
        print("Nenhum vídeo válido encontrado.")
        return

    arquivo = "ultimo_video.json"
    ultimo_video = None

    if os.path.exists(arquivo):
        try:
            with open(arquivo, "r", encoding="utf-8") as f:
                dados = json.load(f)
                ultimo_video = dados.get("video_id")

        except json.JSONDecodeError:
            print("Arquivo ultimo_video.json inválido.")
            ultimo_video = None

    # Se o arquivo ainda não existe, registra o vídeo atual
    # sem mandar notificação
    if ultimo_video is None:
        with open(arquivo, "w", encoding="utf-8") as f:
            json.dump(
                {"video_id": video["id"]},
                f,
                ensure_ascii=False,
                indent=4
            )

        print("Vídeo atual registrado. Nenhuma notificação enviada.")
        return

    if ultimo_video == video["id"]:
        print("Vídeo já foi notificado.")
        return

    embed = discord.Embed(
        title=video["titulo"],
        description="-# Saiu vídeo novo!",
        url=video["link"],
        color=0xbc69b3
    )

    embed.set_author(
        name="Haiko",
        url="https://www.youtube.com/@haikofeioso"
    )

    embed.set_image(url=video["thumbnail"])

    await canal.send(
        content="<@&1556866496461012993>",
        embed=embed,
        allowed_mentions=discord.AllowedMentions(
            roles=True
        )
    )

    with open(arquivo, "w", encoding="utf-8") as f:
        json.dump(
            {"video_id": video["id"]},
            f,
            ensure_ascii=False,
            indent=4
        )

    print("Vídeo notificado com sucesso:", video["titulo"])


@bot.command()
@commands.has_permissions(administrator=True)
async def youtube(ctx):
    canal = bot.get_channel(DISCORD_CHANNEL_ID)

    if ctx.channel.id != bot.get_channel(DISCORD_CHANNEL_ID):
        await ctx.message.delete()
        return

    await ctx.message.delete()

    if canal is None:
        await ctx.send("Canal não encontrado.")
        return

    video = buscar_video_novo()

    if video is None:
        await ctx.send("Nenhum vídeo válido encontrado.")
        return

    embed = discord.Embed(
        title=video["titulo"],
        description="-# Saiu vídeo novo!",
        url=video["link"],
        color=0xbc69b3
    )

    embed.set_author(
        name="Haiko",
        url="https://www.youtube.com/@haikofeioso"
    )

    embed.set_image(url=video["thumbnail"])

    await canal.send(
        content="<@&1556866496461012993>",
        embed=embed,
        allowed_mentions=discord.AllowedMentions(
            roles=True
        )
    )


@youtube.error
async def youtube_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send(
            "-# Você precisa ser administrador para usar esse comando.",
            delete_after=5
        )


@app_commands.allowed_contexts(
    guilds=True,
    dms=True,
    private_channels=True
)
@app_commands.allowed_installs(
    guilds=True,
    users=True
)

@bot.tree.command(name="avatar", description="Mostra o avatar de um usuário") #Avatar (/)
@app_commands.describe(usuario="Usuário que você quer ver o avatar")
async def avatar(interaction: discord.Interaction, usuario: discord.User):

    embed = discord.Embed(
        title=f"Avatar de {usuario.display_name}",
        color=0xbc69b3
    )

    url = usuario.display_avatar.url

    embed.set_image(url=url)

    await interaction.response.send_message(embed=embed)

webserver.keep_alive()
bot.run(token, log_handler=handler, log_level=logging.DEBUG)
