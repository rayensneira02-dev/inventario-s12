# Gestión de inventario

Proyecto de la semana 12 de Bases de Datos Relacionales. Con Flask y PostgreSQL se pueden crear, buscar y editar productos. Solo el rol administrador puede eliminarlos.

## Probar la app completa en Windows

1. En pgAdmin, crea la base `inventario_s12`. Abre su herramienta de consultas y ejecuta `schema.sql`.
2. En pgAdmin, crea el rol `inventario_app` con contraseña y permiso de inicio de sesión. Con la cuenta que creó las tablas, ejecuta estos permisos en `inventario_s12`.

   ```sql
   GRANT CONNECT ON DATABASE inventario_s12 TO inventario_app;
   GRANT USAGE ON SCHEMA public TO inventario_app;
   GRANT SELECT, INSERT ON usuarios TO inventario_app;
   GRANT SELECT, INSERT, UPDATE, DELETE ON productos TO inventario_app;
   GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO inventario_app;
   ```

3. Abre PowerShell en esta carpeta y reemplaza `TU_CLAVE` por la contraseña de `inventario_app`. Si usas `@` o `#` en ella, escríbelos como `%40` o `%23` en la dirección.

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   $env:DATABASE_URL = 'postgresql://inventario_app:TU_CLAVE@127.0.0.1:5432/inventario_s12'
   $env:SECRET_KEY = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
   .\.venv\Scripts\python.exe -m flask --app app:create_app crear-cuenta --rol admin
   .\.venv\Scripts\python.exe -m flask --app app:create_app crear-cuenta --rol usuario
   .\.venv\Scripts\waitress-serve.exe --listen=127.0.0.1:8080 --call app:create_app
   ```

4. Abre [el inventario local](http://127.0.0.1:8080/). Inicia sesión, guarda un cuaderno, cambia el stock y búscalo por código. Corre las pruebas de validación con `.\.venv\Scripts\python.exe -m unittest -v`.

## Publicar la demo en GitHub Pages

Sube el **contenido** de esta carpeta a un repositorio público. En **Settings → Pages**, elige **Deploy from a branch**, selecciona **main** y **/docs**, y guarda. Abre el enlace que muestra GitHub, prueba un producto y pega el enlace en el informe.

La demo permite probar los dos roles y el inventario con datos guardados en el navegador. Usa los pasos de Windows para probar el inicio de sesión con contraseña y PostgreSQL.

## Publicar la app Flask en un servidor

En el servidor, instala las dependencias y ejecuta `schema.sql` en PostgreSQL. Configura `DATABASE_URL`, `SECRET_KEY` y `APP_HTTPS=1` como variables privadas. Usa el HTTPS del alojamiento o de un proxy y deja Waitress en una dirección interna. Si PostgreSQL está en otro servidor, usa SSL para la conexión.

Desde otra red, abre la app por HTTPS y prueba ambos roles. Para mantener la base, haz un respaldo con `pg_dump` y comprueba que puedas restaurarlo.
