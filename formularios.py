"""
Formularios con Flask-WTF.
Incluyen validación del lado del servidor y token CSRF automático.
Las opciones de los SelectField que vienen de la BD se cargan en cada ruta.
"""
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import (StringField, PasswordField, SubmitField, BooleanField,
                     IntegerField, TextAreaField, SelectField,
                     SelectMultipleField, DateField)
from wtforms.validators import (InputRequired, DataRequired, Email, Length,
                                EqualTo, Optional, NumberRange, Regexp)

from utilidades import comprobar_img

EXT_IMG = ["jpg", "jpeg", "png", "webp"]
MSG_IMG = "Solo imágenes JPG, PNG o WEBP"


def campo_imagen(etiqueta="Imagen"):
    return FileField(etiqueta, validators=[Optional(), FileAllowed(EXT_IMG, MSG_IMG), comprobar_img(2)])


# ------------------------- Autenticación -------------------------
class Registro(FlaskForm):
    rBattletag = StringField("Battletag", validators=[
        InputRequired(message="Ingresa tu Battletag"),
        Regexp(r"^[A-Za-z0-9À-ÿ]{3,12}#[0-9]{4,5}$", message="Formato: Nombre#1234")])
    rNombre = StringField("Nombre(s)", validators=[InputRequired(), Length(min=3, max=50, message="Ingresa un nombre válido")])
    rApellidos = StringField("Apellidos", validators=[InputRequired(), Length(min=1, max=150, message="Ingresa un apellido válido")])
    rCorreo = StringField("Correo", validators=[InputRequired(), Email(message="Correo no válido"), Length(max=120)])
    rPass = PasswordField("Contraseña", validators=[InputRequired(message="Este campo es obligatorio"),
                                                    Length(min=8, message="Mínimo 8 caracteres")])
    rConfirm = PasswordField("Confirmar contraseña", validators=[InputRequired(message="Confirma tu contraseña"),
                                                                 EqualTo("rPass", message="Las contraseñas no coinciden")])
    rTYC = BooleanField("Acepto la política de uso y privacidad",
                        validators=[DataRequired(message="Debes aceptar los términos")])
    rSubmit = SubmitField("Registrarme")


class Login(FlaskForm):
    lUser = StringField("Correo", validators=[InputRequired(message="Ingresa tu correo"), Email(message="Correo no válido")])
    lPass = PasswordField("Contraseña", validators=[InputRequired(message="Ingresa tu contraseña")])
    lSubmit = SubmitField("Iniciar sesión")


# ------------------------- Héroes -------------------------
class HeroeForm(FlaskForm):
    nombre = StringField("Nombre", validators=[InputRequired(), Length(max=40)])
    slug = StringField("Slug (para la URL, sin espacios)", validators=[
        InputRequired(), Length(max=40), Regexp(r"^[a-z0-9-]+$", message="Solo minúsculas, números y guiones")])
    id_clase = SelectField("Rol", coerce=int, validators=[InputRequired()])
    subrol = StringField("Subrol", validators=[Optional(), Length(max=30)])
    vida = IntegerField("Vida (déjalo vacío si aún no lo sabes)", validators=[Optional(), NumberRange(min=1, max=2000)])
    armadura = IntegerField("Armadura", validators=[Optional(), NumberRange(min=0, max=2000)])
    escudo = IntegerField("Escudo", validators=[Optional(), NumberRange(min=0, max=2000)])
    dificultad = SelectField("Dificultad", coerce=int, choices=[(1, "Fácil"), (2, "Media"), (3, "Difícil")])
    temporada_lanzamiento = StringField("Lanzamiento", validators=[Optional(), Length(max=40)])
    descripcion = TextAreaField("Descripción", validators=[InputRequired()])
    stats_verificadas = BooleanField("Estadísticas completas (ya verificadas en el juego)")
    imagen = campo_imagen()
    submit = SubmitField("Guardar")


class HabilidadForm(FlaskForm):
    nombre = StringField("Nombre", validators=[InputRequired(), Length(max=60)])
    tipo = SelectField("Tipo", choices=["Arma", "Habilidad", "Definitiva", "Pasiva", "Perk menor", "Perk mayor"])
    descripcion = TextAreaField("Descripción", validators=[Optional()])
    danio = StringField("Daño", validators=[Optional(), Length(max=60)])
    sanacion = StringField("Sanación", validators=[Optional(), Length(max=60)])
    enfriamiento = StringField("Enfriamiento (cooldown)", validators=[Optional(), Length(max=30)])
    consejo = TextAreaField("Cuándo y cómo usarla", validators=[Optional()])
    submit = SubmitField("Guardar")


# ------------------------- Composiciones -------------------------
class ArquetipoForm(FlaskForm):
    descripcion = TextAreaField("Descripción", validators=[InputRequired()])
    fortalezas = TextAreaField("Fortalezas", validators=[Optional()])
    debilidades = TextAreaField("Debilidades", validators=[Optional()])
    id_gana_a = SelectField("Le gana a", coerce=int)
    imagen = campo_imagen()
    submit = SubmitField("Guardar")


class ComposicionForm(FlaskForm):
    nombre = StringField("Nombre de la variante", validators=[InputRequired(), Length(max=60)])
    id_arquetipo = SelectField("Arquetipo", coerce=int)
    descripcion = TextAreaField("Descripción", validators=[InputRequired()])
    como_jugar = TextAreaField("Cómo jugarla", validators=[Optional()])
    heroes = SelectMultipleField("Héroes (Ctrl/Cmd + clic para varios)", coerce=int,
                                 validators=[InputRequired(message="Elige al menos un héroe")])
    imagen = campo_imagen()
    submit = SubmitField("Guardar")


# ------------------------- Mapas -------------------------
MODOS = ["Control", "Escolta", "Híbrido", "Empuje", "Flashpoint"]


class MapaForm(FlaskForm):
    nombre = StringField("Nombre", validators=[InputRequired(), Length(max=60)])
    modo = SelectField("Modo", choices=MODOS)
    descripcion = TextAreaField("Descripción", validators=[Optional()])
    imagen = campo_imagen()
    submit = SubmitField("Guardar")


class PosicionamientoForm(FlaskForm):
    id_heroe = SelectField("Héroe", coerce=int)
    efectividad = SelectField("Efectividad", coerce=int, choices=[(i, f"{i} / 5") for i in range(1, 6)])
    zona = StringField("Zona recomendada", validators=[InputRequired(), Length(max=120)])
    explicacion = TextAreaField("¿Por qué funciona aquí?", validators=[InputRequired()])
    submit = SubmitField("Guardar")


# ------------------------- Temporada -------------------------
class ParcheForm(FlaskForm):
    temporada = IntegerField("Temporada", validators=[InputRequired(), NumberRange(min=1, max=99)])
    titulo = StringField("Título", validators=[InputRequired(), Length(max=120)])
    tipo = SelectField("Tipo", choices=["Inicio de temporada", "Mitad de temporada", "Hotfix"])
    fecha = DateField("Fecha", validators=[InputRequired()])
    resumen_meta = TextAreaField("Cómo cambió el meta", validators=[Optional()])
    submit = SubmitField("Guardar")


class CambioForm(FlaskForm):
    id_heroe = SelectField("Héroe", coerce=int)
    habilidad = StringField("Habilidad", validators=[Optional(), Length(max=60)])
    detalle = StringField("Cambio", validators=[InputRequired(), Length(max=255)])
    tipo = SelectField("Tipo", choices=["Buff", "Nerf", "Ajuste", "Rework"])
    submit = SubmitField("Guardar")


class NovedadForm(FlaskForm):
    temporada = IntegerField("Temporada", validators=[InputRequired(), NumberRange(min=1, max=99)])
    categoria = SelectField("Categoría", choices=["Héroe", "Mapa", "Rework", "Evento", "Sistema", "Meta"])
    titulo = StringField("Título", validators=[InputRequired(), Length(max=120)])
    contenido = TextAreaField("Contenido", validators=[InputRequired()])
    id_heroe = SelectField("Héroe relacionado (opcional)", coerce=int)
    fecha = DateField("Fecha", validators=[InputRequired()])
    destacado = BooleanField("Destacar en portada")
    imagen = campo_imagen()
    submit = SubmitField("Guardar")


class GuiaForm(FlaskForm):
    titulo = StringField("Título", validators=[InputRequired(), Length(max=120)])
    categoria = SelectField("Categoría", choices=["Macro", "Posicionamiento", "Definitivas", "Fundamentos"])
    nivel = SelectField("Nivel", choices=["Todos", "Nuevo", "Veterano"])
    contenido = TextAreaField("Contenido", validators=[InputRequired()])
    orden = IntegerField("Orden", default=0, validators=[Optional()])
    submit = SubmitField("Guardar")


class RolUsuarioForm(FlaskForm):
    id_rol = SelectField("Rol", coerce=int)
    submit = SubmitField("Cambiar")
