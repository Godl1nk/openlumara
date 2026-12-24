# Monitoring

Enable **Monitoring** under **Settings → Your Modules** and restart OpenLumara. Open the heartbeat button below Terminal or click the TTFT and GPU chip in the chat header. The page opens inside the WebUI and inherits the active theme. Request timing works as soon as the module is enabled.

Copy the entire `monitoring` directory into `user_modules/`. The module registers its own dashboard endpoint and observes the existing API client while enabled.

## llama-swap

When the active model's provider is [llama-swap](https://github.com/mostlygeek/llama-swap), the module also reads its `/running` list and `/logs/stream/upstream`, the same engine lines that `docker logs` shows. It uses that provider's URL and API key, so there is nothing to set up and no Docker access is needed. The page then shows which model is loaded, live prompt and decode progress, and activity from other clients of the same server.

Engines that report timings only at the end of a reply (Strata) also get a live tok/s in the chat header, taken from their log about once a second. Timings the server streams itself always win. Only Strata log lines are recognised. The log does not name the client, so live figures assume the engine runs one request at a time. Turn off **Llama Swap Logs** in the module settings to stop reading them.

## Inference host hardware

Copy [hardware.py](hardware.py) to the machine running the LLM. Ubuntu and other Linux hosts need only Python 3. CPU, RAM, and swap come from `/proc`. Other platforms can install `psutil` for those readings. GPU readings use installed NVIDIA driver tools or Linux AMD driver sensors.

Generate a random token and keep it as a secret.

```bash
python3 -c 'import secrets; print(secrets.token_urlsafe(32))'
read -rsp 'Collector token: ' OPENLUMARA_MONITOR_TOKEN
export OPENLUMARA_MONITOR_TOKEN
python3 hardware.py
```

### Existing WireGuard tunnel

If the OpenLumara server and inference host already share a WireGuard network, run the collector on the inference host's tunnel IP. For example, with OpenLumara at `10.0.0.1` and the inference host at `10.0.0.2`, use the following command in place of `python3 hardware.py` above.

```bash
python3 hardware.py --bind 10.0.0.2 --allow-peer 10.0.0.1
```

Set **Collector URL** to `http://10.0.0.2:8765/stats` and enable **Collector WireGuard** in Monitoring settings. Paste the collector token in the masked field directly below the URL and click **Save token**. The module uses the saved token immediately. `OPENLUMARA_MONITOR_TOKEN` on the OpenLumara server remains a fallback for existing setups. Verify that the route uses the WireGuard interface. If the inference host has a firewall, allow TCP 8765 only from the OpenLumara tunnel IP on that interface. Keep port 8765 off public port forwarding.

### Ubuntu service

Copy `hardware.py` and [openlumara-monitor.service](openlumara-monitor.service) to the inference host. From that directory, install the service and create a token if it does not already exist.

```bash
sudo install -d -m 0755 /opt/openlumara-monitor
sudo install -d -m 0700 /etc/openlumara-monitor
sudo install -m 0644 hardware.py /opt/openlumara-monitor/hardware.py
sudo install -m 0644 openlumara-monitor.service /etc/systemd/system/openlumara-monitor.service
sudo sh -c 'umask 077; test -s /etc/openlumara-monitor/token || python3 -c "import secrets; print(secrets.token_urlsafe(32))" > /etc/openlumara-monitor/token'
printf 'MONITOR_BIND=10.0.0.2\nMONITOR_PEER=10.0.0.1\n' | sudo tee /etc/openlumara-monitor/network.conf
sudo systemctl daemon-reload
sudo systemctl enable --now openlumara-monitor.service
systemctl is-active openlumara-monitor.service
```

In `network.conf`, put your own addresses: `MONITOR_BIND` is the inference host, `MONITOR_PEER` is the OpenLumara server. Transfer the token to the OpenLumara server over a trusted channel and configure it as described above.

### SSH tunnel or HTTPS

On the OpenLumara web server, open an SSH tunnel to the LLM host. Keep the tunnel and collector running while you want to see hardware stats.

```bash
ssh -NT -L 8765:127.0.0.1:8765 llm-user@llm-host
```

In **Settings → Your Modules → Monitoring**, save `http://127.0.0.1:8765/stats` as the **Collector URL** and paste the token in the masked field below it. An HTTPS reverse proxy on the LLM host can also forward `/stats` to the loopback collector. Use the resulting HTTPS URL in the module.

Request history lives in memory for up to one hour or 1,024 completed requests. TTFT measures from OpenLumara to the first streamed output. Stream gaps measure network chunks, which may contain multiple tokens. Prefill and cache figures require backend timing or usage data.
