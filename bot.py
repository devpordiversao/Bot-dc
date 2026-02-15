import discord
from discord import app_commands
from discord.ext import commands, tasks
import json
import os
import asyncio

TOKEN = os.getenv("TOKEN")

STAFF_ROLES = ["Moderador彡「🛡」", "Supervisor 👨‍💻"]
CATEGORIA_TICKETS = "彡   •「🛡」 Suporte"

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree

# ---------------- JSON ----------------

def load_data():
    if not os.path.exists("data.json"):
        with open("data.json", "w") as f:
            json.dump({"paineis": {}, "autos": {}}, f)
    with open("data.json", "r") as f:
        return json.load(f)

def save_data(data):
    with open("data.json", "w") as f:
        json.dump(data, f, indent=4)

# ---------------- PERMISSÃO ----------------

def is_staff(member):
    return any(role.name in STAFF_ROLES for role in member.roles)

# ---------------- VIEW TICKET ----------------

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Fechar Ticket", style=discord.ButtonStyle.red)
    async def fechar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not is_staff(interaction.user):
            await interaction.response.send_message("Sem permissão.", ephemeral=True)
            return
        await interaction.response.send_message("Fechando em 3s...")
        await asyncio.sleep(3)
        await interaction.channel.delete()

# ---------------- VIEW PAINEL ----------------

class PainelView(discord.ui.View):
    def __init__(self, painel_id):
        super().__init__(timeout=None)
        self.painel_id = painel_id

    @discord.ui.button(label="Abrir Ticket", style=discord.ButtonStyle.green)
    async def abrir(self, interaction: discord.Interaction, button: discord.ui.Button):

        # Anti duplicado
        for channel in interaction.guild.channels:
            if channel.name == f"ticket-{interaction.user.id}":
                await interaction.response.send_message("Você já tem ticket aberto.", ephemeral=True)
                return

        categoria = discord.utils.get(interaction.guild.categories, name=CATEGORIA_TICKETS)
        if not categoria:
            categoria = await interaction.guild.create_category(CATEGORIA_TICKETS)

        overwrites = {
            interaction.guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(read_messages=True),
        }

        for role in interaction.guild.roles:
            if role.name in STAFF_ROLES:
                overwrites[role] = discord.PermissionOverwrite(read_messages=True)

        channel = await interaction.guild.create_text_channel(
            name=f"ticket-{interaction.user.id}",
            category=categoria,
            overwrites=overwrites
        )

        data = load_data()
        painel = data["paineis"][self.painel_id]

        embed = discord.Embed(
            title=painel["titulo"],
            description=painel["descricao"],
            color=int(painel["cor"], 16)
        )

        if painel["imagem"]:
            embed.set_image(url=painel["imagem"])

        await channel.send(interaction.user.mention, embed=embed, view=TicketView())
        await interaction.response.send_message("Ticket criado!", ephemeral=True)

# ---------------- COMANDOS ----------------

@tree.command(name="painel", description="Criar ou editar painel")
@app_commands.describe(
    id="ID do painel",
    titulo="Título",
    descricao="Descrição",
    cor="Cor HEX (ex: 5865F2)",
    imagem="Link da imagem (opcional)"
)
async def painel(interaction: discord.Interaction, id: str, titulo: str, descricao: str, cor: str, imagem: str = ""):
    if not is_staff(interaction.user):
        await interaction.response.send_message("Sem permissão.", ephemeral=True)
        return

    data = load_data()
    data["paineis"][id] = {
        "titulo": titulo,
        "descricao": descricao,
        "cor": cor,
        "imagem": imagem
    }
    save_data(data)

    await interaction.response.send_message(f"Painel `{id}` salvo!")

@tree.command(name="set_painel", description="Enviar painel no canal")
@app_commands.describe(id="ID do painel")
async def set_painel(interaction: discord.Interaction, id: str):
    if not is_staff(interaction.user):
        await interaction.response.send_message("Sem permissão.", ephemeral=True)
        return

    data = load_data()

    if id not in data["paineis"]:
        await interaction.response.send_message("Painel não existe.", ephemeral=True)
        return

    painel = data["paineis"][id]

    embed = discord.Embed(
        title=painel["titulo"],
        description=painel["descricao"],
        color=int(painel["cor"], 16)
    )

    if painel["imagem"]:
        embed.set_image(url=painel["imagem"])

    await interaction.channel.send(embed=embed, view=PainelView(id))
    await interaction.response.send_message("Painel enviado!", ephemeral=True)

# ---------------- AUTO MENSAGEM ----------------

async def auto_loop():
    await bot.wait_until_ready()
    while not bot.is_closed():
        data = load_data()
        for auto_id, auto in data["autos"].items():
            channel = bot.get_channel(auto["canal"])
            if channel:
                if auto["embed"]:
                    embed = discord.Embed(
                        title=auto["titulo"],
                        description=auto["descricao"],
                        color=int(auto["cor"], 16)
                    )
                    if auto["imagem"]:
                        embed.set_image(url=auto["imagem"])
                    await channel.send(embed=embed)
                else:
                    await channel.send(auto["descricao"])
        await asyncio.sleep(60)

@tree.command(name="automensagem", description="Criar mensagem automática")
@app_commands.describe(
    id="ID da automensagem",
    canal="Canal",
    tempo="Tempo em minutos",
    embed="True para embed, False para normal",
    titulo="Título (se embed)",
    descricao="Descrição",
    cor="Cor HEX (se embed)",
    imagem="Link da imagem"
)
async def automensagem(interaction: discord.Interaction, id: str, canal: discord.TextChannel, tempo: int, embed: bool, titulo: str = "", descricao: str = "", cor: str = "5865F2", imagem: str = ""):
    if not is_staff(interaction.user):
        await interaction.response.send_message("Sem permissão.", ephemeral=True)
        return

    data = load_data()
    data["autos"][id] = {
        "canal": canal.id,
        "tempo": tempo,
        "embed": embed,
        "titulo": titulo,
        "descricao": descricao,
        "cor": cor,
        "imagem": imagem
    }
    save_data(data)

    await interaction.response.send_message("Automensagem salva!")

@tree.command(name="deleteauto", description="Deletar automensagem")
@app_commands.describe(id="ID da automensagem")
async def deleteauto(interaction: discord.Interaction, id: str):
    if not is_staff(interaction.user):
        await interaction.response.send_message("Sem permissão.", ephemeral=True)
        return

    data = load_data()
    if id in data["autos"]:
        del data["autos"][id]
        save_data(data)
        await interaction.response.send_message("Automensagem removida!")
    else:
        await interaction.response.send_message("ID não encontrada.", ephemeral=True)

@tree.command(name="help", description="Ver comandos")
async def help_cmd(interaction: discord.Interaction):
    embed = discord.Embed(
        title="Comandos",
        description="""
/painel  
/set_painel  
/automensagem  
/deleteauto  
/help
        """,
        color=0x5865F2
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)

# ---------------- READY ----------------

@bot.event
async def on_ready():
    await tree.sync()
    bot.add_view(TicketView())
    print(f"Bot online como {bot.user}")

bot.loop.create_task(auto_loop())
bot.run(TOKEN)
