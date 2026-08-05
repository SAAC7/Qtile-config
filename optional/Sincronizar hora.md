# Guía de Sincronización y Corrección de Hora/Fecha en Arch Linux

Esta guía permite solucionar desfasajes severos de hora/fecha en Arch Linux causados por la descarga total de la batería del equipo en redes con restricciones o bloqueo del servicio NTP.

---

## Contexto del Problema

Cuando el equipo se queda completamente sin batería, la BIOS/RTC pierde la hora guardada y se reinicia a una fecha antigua (ej. 2021). 

Al iniciar el sistema:
1. El desfasaje de años impide las conexiones SSL/TLS y hace que `systemd-timesyncd` descarte las respuestas por discrepancia extrema de época.
2. Ciertas redes bloquean o limitan los paquetes UDP en el puerto 123 (NTP por defecto).

---

## Diagnóstico Inicial

Para verificar el estado del reloj y la conexión NTP:

```bash
timedatectl status
```

**Puntos a observar:**
- `System clock synchronized: no`
- `RTC time`: Muestra un año o fecha desactualizada (ej. 2021).
- `Time zone`: Debe indicar la zona horaria correcta (ej. `America/Guatemala`).

---

## Método 1: Intentar Sincronización Automática (NTP con Servidores Alternativos)

Si la red permite tráfico UDP pero los servidores por defecto de Arch fallan, cambia los servidores NTP por los de Google y Cloudflare.

### 1. Modificar la configuración de timesyncd

Edita el archivo de configuración:

```bash
sudo micro /etc/systemd/timesyncd.conf
```
*(O usa tu editor preferido: `sudo vim /etc/systemd/timesyncd.conf`)*

Asegúrate de ajustar/descomentar las siguientes líneas dentro de la sección `[Time]`:

```ini
[Time]
NTP=time.google.com time.cloudflare.com
FallbackNTP=0.arch.pool.ntp.org 1.arch.pool.ntp.org
```

### 2. Reiniciar el servicio NTP

```bash
sudo systemctl restart systemd-timesyncd
```

### 3. Verificar sincronización

```bash
timedatectl status
```

Si tras unos segundos `System clock synchronized` cambia a `yes`, el problema quedó resuelto. Si continúa en `no` o la hora sigue incorrecta, pasa al **Método 2**.

---

## Método 2: Ajuste Manual Forzado (Recomendado tras descarga de BIOS)

Si la red bloquea NTP o el salto de fecha es demasiado grande, realiza el ajuste manual paso a paso:

### Paso 1: Desactivar la sincronización NTP

Es necesario deshabilitar NTP antes de aplicar la hora manualmente para evitar conflictos:

```bash
sudo timedatectl set-ntp false
```

### Paso 2: Establecer la fecha y hora actual

Aplica la fecha y hora correctas utilizando el formato `"YYYY-MM-DD HH:MM:SS"`:

```bash
sudo timedatectl set-time "YYYY-MM-DD HH:MM:SS"
```

*Ejemplo:*
```bash
sudo timedatectl set-time "2026-08-04 19:20:00"
```

### Paso 3: Sincronizar el Reloj de Hardware (RTC/BIOS)

Escribe la hora del sistema en la memoria de la BIOS para corregir el desfasaje de hardware:

```bash
sudo hwclock --systohc
```

### Paso 4: Reactivar la Sincronización Automática NTP

Una vez corregida la fecha base en el sistema y en el RTC, reactiva el servicio para mantener el reloj actualizado:

```bash
sudo timedatectl set-ntp true
```

---

## Comprobación Final

Ejecuta nuevamente el comando de diagnóstico:

```bash
timedatectl status
```

**Estado esperado:**
- **Local time:** Muestra la fecha y hora local actual.
- **RTC time:** Coincide con la fecha del sistema (año actual).
- **Time zone:** `America/Guatemala (CST, -0600)`
- **System clock synchronized:** `yes`
