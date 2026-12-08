Mi hipótesis

Tu bocina anuncia que además de recibir audio, también puede enviarlo (se declara como A2DP source). Por eso PipeWire arma el perfil a2dp-duplex y crea ese nodo raro bluez_input con su loopback, que ya había notado en tu wpctl status. El loopback manda el audio de ese nodo de vuelta a la misma bocina (los streams 78-80 del wpctl status), y eso puede estar estorbando el stream A2DP normal. Esta bocina solo necesita que la PC le envíe audio.

Probemos sacar el rol que habilita el modo duplex. Es reversible borrando un archivo.

Prueba: quitar el rol a2dp_sink
bash
mkdir -p ~/.config/wireplumber/wireplumber.conf.d
nano ~/.config/wireplumber/wireplumber.conf.d/51-bluez-roles.conf
monitor.bluez.properties = {
  bluez5.roles = [ a2dp_source bap_sink bap_source hfp_hf hsp_hs hfp_ag hsp_ag ]
}

Reiniciá WirePlumber y reconectá la bocina (sin "remove", solo desconectar y conectar):

bash
systemctl --user restart wireplumber
bluetoothctl disconnect 08:EB:ED:CA:F5:5B
sleep 3
bluetoothctl connect 08:EB:ED:CA:F5:5B
pactl list cards | grep -A 12 "Profiles:"
