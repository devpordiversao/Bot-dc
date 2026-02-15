
import discord
from discord.ext import commands
from discord.ui import View, Button, Modal, TextInput
import json
import os

TOKEN = os.getenv("TOKEN")

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

def carregar_config():
    with open("config.json", "r") as f:
        return json.load(f)

def salvar_config(data):
    with open("config.json", "w") as f:
        json.dump(data, f, indent=4)

class EditarPainelModal(Modal, title="Editar Painel"):
    titulo = TextInput(label="Título", required=True)
    descricao = TextInput(label="Descrição", style=discord.TextStyle.paragraph)
    rodape = TextInput(label="Rodapé")
    cor = TextInput(label="Cor HEX (ex: 5865F2)")

    async def on_submit(self, interaction: discord.Interaction):
        config = carregar_config()
        config["painel"]["titulo"] = self.titulo.value
        config["painel"]["descricao"] = self.descricao.value
        config["painel"]["rodape"] = self.rodape.value
        config["painel"]["cor"] = int(self.cor.value, 16)
        salvar_config(config)
        await interaction.response.send_message("✅ Painel atualizado! Use !painel novamente.", ephemeral=True)

class TicketView(View):
    def __init__(self):
        super().__init__(timeout=None)
        fechar = Button(label="Fechar Ticket", style=discord.ButtonStyle.red, emoji="🔒")
        fechar.callback = self.fechar_ticket
        self.add_item(fechar)

    async def fechar_ticket(self, interaction: discord.Interaction):
        await interaction.response.send_message("🔒 Ticket será fechado em 5 segundos...")
        await interaction.channel.delete(delay=5)

class PainelView(View):
    def __init__(self):
        super().__init__(timeout=None)

        abrir = Button(label="Abrir Ticket", style=discord.ButtonStyle.green, emoji="🎫")
        abrir.callback = self.abrir_ticket
        self.add_item(abrir)

        editar = Button(label="Editar Painel", style=discord.ButtonStyle.blurple, emoji="✏")
        editar.callback = self.editar_painel
        self.add_item(editar)

    async def abrir_ticket(self, interaction: discord.Interaction):
        guild = interaction.guild
        user = interaction.user

        categoria = discord.utils.get(guild.categories, name="Tickets")
        if not categoria:
            categoria = await guild.create_category("Tickets")

        canal = await guild.create_text_channel(
            name=f"ticket-{user.name}",
            category=categoria,
            overwrites={
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
                guild.me: discord.PermissionOverwrite(read_messages=True)
            }
        )

        config = carregar_config()

        embed = discord.Embed(
            title=config["ticket"]["titulo"],
            description=config["ticket"]["descricao"],
            color=config["ticket"]["cor"]
        )
        embed.set_footer(text=config["ticket"]["rodape"])

        await canal.send(user.mention, embed=embed, view=TicketView())
        await interaction.response.send_message(f"✅ Ticket criado: {canal.mention}", ephemeral=True)

    async def editar_painel(self, interaction: discord.Interaction):
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Apenas administradores.", ephemeral=True)
            return

        await interaction.response.send_modal(EditarPainelModal())

@bot.command()
@commands.has_permissions(administrator=True)
async def painel(ctx):
    config = carregar_config()

    embed = discord.Embed(
        title=config["painel"]["titulo"],
        description=config["painel"]["descricao"],
        color=config["painel"]["cor"]
    )
    embed.set_footer(text=config["painel"]["rodape"])

    await ctx.send(embed=embed, view=PainelView())

@bot.event
async def on_ready():
    print(f"Bot online como {bot.user}")
    bot.add_view(PainelView())
    bot.add_view(TicketView())

bot.run(TOKEN)
