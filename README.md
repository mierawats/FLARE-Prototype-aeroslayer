# FLARE Source Code V3

This V3 package keeps the clean dashboard structure from the previous design while adding the latest response-readiness framing.

## V3 includes

- Clean Streamlit layout with sidebar controls.
- Live replay from T+0 using Streamlit session state.
- Aircraft path, reliability graph, meter, event log, and packet panel update by replay time.
- FLARE Readiness Packet.
- Response Readiness Level.
- Recommended Ground Action.
- Page title: `FLARE Prototype - aeroslayer`.

## How to run

```bash
python -m pip install -r requirements.txt
python src/generate_data.py
python -m streamlit run src/dashboard.py
```

## Recording tip

Use the sidebar button:

`▶ Start live replay from T+0`

Recommended scenarios:
- Scenario A: communication degradation during stable flight
- Scenario B: communication loss + gradual route deviation
- Scenario D: temporary communication delay / false-positive check
