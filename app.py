"""Inventario de productos con Flask y PostgreSQL."""

import os
import re
import secrets
from contextlib import contextmanager
from datetime import timedelta
from decimal import Decimal
from functools import wraps

import click
import psycopg2
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from psycopg2.extras import RealDictCursor
from werkzeug.security import check_password_hash, generate_password_hash


def validar_producto(codigo, nombre, stock_raw, precio_raw):
    errores = []
    codigo = (codigo or "").strip().upper()
    nombre = (nombre or "").strip()
    stock = precio = None
    if not 1 <= len(codigo) <= 40:
        errores.append("El código debe tener entre 1 y 40 caracteres.")
    if not 1 <= len(nombre) <= 120:
        errores.append("El nombre debe tener entre 1 y 120 caracteres.")
    stock_texto = str(stock_raw).strip()
    if re.fullmatch(r"[0-9]{1,10}", stock_texto) and int(stock_texto) <= 2147483647:
        stock = int(stock_texto)
    else:
        errores.append("El stock debe ser un entero entre 0 y 2147483647.")
    precio_texto = str(precio_raw).strip()
    if re.fullmatch(r"[0-9]{1,10}([.][0-9]{1,2})?", precio_texto):
        precio = Decimal(precio_texto)
    else:
        errores.append("Ingresa un precio desde cero, con hasta diez enteros y dos decimales.")
    return errores, codigo, nombre, stock, precio


def create_app():
    app = Flask(__name__)
    clave = os.environ.get("SECRET_KEY", "")
    origen = os.environ.get("DATABASE_URL", "")
    if len(clave) < 32 or not origen:
        raise RuntimeError("Configura SECRET_KEY y DATABASE_URL antes de iniciar Flask.")
    app.config.update(
        SECRET_KEY=clave,
        MAX_CONTENT_LENGTH=16 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("APP_HTTPS") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
        SESSION_REFRESH_EACH_REQUEST=False,
    )
    hash_de_prueba = generate_password_hash(secrets.token_urlsafe(24))

    @contextmanager
    def cursor_db():
        """Cierra la conexión y deshace los cambios si hay un error."""
        conexion = psycopg2.connect(origen, connect_timeout=5, cursor_factory=RealDictCursor)
        try:
            with conexion, conexion.cursor() as cursor:
                yield cursor
        finally:
            conexion.close()

    @app.cli.command("crear-cuenta")
    @click.option("--rol", type=click.Choice(["admin", "usuario"]), default="usuario")
    @click.option("--nombre", prompt="Nombre")
    @click.option("--correo", prompt="Correo")
    @click.password_option(confirmation_prompt=True)
    def crear_cuenta(rol, nombre, correo, password):
        """Crea una cuenta de inventario."""
        nombre, correo = nombre.strip(), correo.strip().lower()
        if not 1 <= len(nombre) <= 120 or len(correo) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", correo):
            raise click.ClickException("Revisa el nombre y el correo.")
        if not 12 <= len(password) <= 128:
            raise click.ClickException("La contraseña debe tener entre 12 y 128 caracteres.")
        try:
            with cursor_db() as cursor:
                cursor.execute(
                    "INSERT INTO usuarios (nombre, correo, password_hash, rol) VALUES (%s, %s, %s, %s)",
                    (nombre, correo, generate_password_hash(password), rol),
                )
        except psycopg2.IntegrityError as error:
            raise click.ClickException("Ese correo ya está registrado.") from error
        except psycopg2.Error as error:
            app.logger.exception("No se pudo crear la cuenta.")
            raise click.ClickException("Verifica la conexión y que el esquema esté instalado.") from error
        click.echo("Cuenta creada.")

    @app.template_global()
    def token_csrf():
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(32)
        return session["csrf"]

    @app.before_request
    def revisar_formulario():
        if request.method == "POST":
            esperado = session.get("csrf", "").encode()
            recibido = request.form.get("csrf", "").encode()
            if not esperado or not secrets.compare_digest(esperado, recibido):
                abort(400, "Formulario inválido. Recarga la página.")

    @app.after_request
    def cabeceras(respuesta):
        respuesta.headers["Cache-Control"] = "no-store"
        respuesta.headers["X-Content-Type-Options"] = "nosniff"
        respuesta.headers["X-Frame-Options"] = "DENY"
        if app.config["SESSION_COOKIE_SECURE"]:
            respuesta.headers["Strict-Transport-Security"] = "max-age=31536000"
        return respuesta

    def login_required(vista):
        @wraps(vista)
        def protegida(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            return vista(*args, **kwargs)
        return protegida

    @app.get("/")
    def index():
        return redirect(url_for("productos" if "user_id" in session else "login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "GET":
            return render_template("login.html")
        correo = request.form.get("correo", "").strip().lower()
        password = request.form.get("password", "")
        if not 1 <= len(correo) <= 254 or not 1 <= len(password) <= 128:
            flash("Credenciales inválidas.", "danger")
            return render_template("login.html"), 401
        try:
            with cursor_db() as cursor:
                cursor.execute("SELECT id_usuario, nombre, password_hash, rol FROM usuarios WHERE correo = %s", (correo,))
                usuario = cursor.fetchone()
        except psycopg2.Error:
            app.logger.exception("Error de conexión en el inicio de sesión.")
            flash("El servicio está temporalmente ocupado. Inténtalo de nuevo.", "danger")
            return render_template("login.html"), 503
        hash_guardado = usuario["password_hash"] if usuario else hash_de_prueba
        if not check_password_hash(hash_guardado, password) or not usuario:
            flash("Credenciales inválidas.", "danger")
            return render_template("login.html"), 401
        session.clear()
        session.permanent = True
        session.update(user_id=usuario["id_usuario"], user_nombre=usuario["nombre"], user_rol=usuario["rol"])
        return redirect(url_for("productos"))

    @app.post("/logout")
    @login_required
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.get("/productos")
    @login_required
    def productos():
        buscar = request.args.get("buscar", "").strip()[:120]
        patron = f"%{buscar}%"
        try:
            with cursor_db() as cursor:
                cursor.execute(
                    """SELECT p.id_producto, p.codigo, p.nombre, p.stock, p.precio, u.nombre AS creador
                    FROM productos AS p JOIN usuarios AS u ON p.creado_por = u.id_usuario
                    WHERE p.codigo ILIKE %s OR p.nombre ILIKE %s
                    ORDER BY p.id_producto DESC""",
                    (patron, patron),
                )
                lista = cursor.fetchall()
        except psycopg2.Error:
            app.logger.exception("Error al consultar productos.")
            flash("No se pudo cargar el inventario.", "danger")
            return render_template("productos.html", productos=[], buscar=buscar), 503
        return render_template("productos.html", productos=lista, buscar=buscar)

    @app.post("/productos/crear")
    @app.post("/productos/editar/<int:id_producto>")
    @login_required
    def guardar_producto(id_producto=None):
        if id_producto is not None and id_producto > 2**63 - 1:
            abort(404)
        errores, codigo, nombre, stock, precio = validar_producto(
            request.form.get("codigo"), request.form.get("nombre"),
            request.form.get("stock"), request.form.get("precio"),
        )
        if errores:
            for error in errores:
                flash(error, "warning")
            return redirect(url_for("productos"))
        try:
            with cursor_db() as cursor:
                if id_producto is None:
                    cursor.execute(
                        "INSERT INTO productos (codigo, nombre, stock, precio, creado_por) VALUES (%s, %s, %s, %s, %s)",
                        (codigo, nombre, stock, precio, session["user_id"]),
                    )
                else:
                    cursor.execute(
                        """UPDATE productos SET codigo = %s, nombre = %s, stock = %s, precio = %s,
                        actualizado_en = CURRENT_TIMESTAMP WHERE id_producto = %s""",
                        (codigo, nombre, stock, precio, id_producto),
                    )
                    if cursor.rowcount == 0:
                        abort(404)
            flash("Producto guardado.", "success")
        except psycopg2.IntegrityError:
            flash("El código ya existe o los datos no cumplen las reglas.", "danger")
        except psycopg2.Error:
            app.logger.exception("Error al guardar un producto.")
            flash("No se pudo guardar el producto.", "danger")
        return redirect(url_for("productos"))

    @app.post("/productos/eliminar/<int:id_producto>")
    @login_required
    def eliminar_producto(id_producto):
        if session.get("user_rol") != "admin":
            abort(403, "Solo la cuenta administradora puede eliminar productos.")
        if id_producto > 2**63 - 1:
            abort(404)
        try:
            with cursor_db() as cursor:
                cursor.execute("DELETE FROM productos WHERE id_producto = %s", (id_producto,))
                if cursor.rowcount == 0:
                    abort(404)
            flash("Producto eliminado.", "success")
        except psycopg2.Error:
            app.logger.exception("Error al eliminar un producto.")
            flash("No se pudo eliminar el producto.", "danger")
        return redirect(url_for("productos"))

    return app
