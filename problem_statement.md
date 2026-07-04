# Problem Statement

When a factory wants to deploy a new AMR or update an existing AMR's software version, the
deployment team must answer one question:

> Can this robot correctly join the fleet without violating the release gate?

A simple Gazebo demo is not enough. The robot must prove that it can:

- receive VDA 5050 orders,
- publish valid state and connection messages,
- expose its capabilities through factsheet data,
- execute warehouse missions,
- recover from MQTT/network failure,
- provide telemetry evidence,
- and produce an acceptance report before production deployment.

This project automates that pre-deployment acceptance process, so the go/no-go decision is based
on repeatable, standard-aligned evidence rather than a demo that "looked fine."

See [specs/product-vision.md](./specs/product-vision.md) for the business framing and
[specs/vda5050-spec.md](./specs/vda5050-spec.md) for the full specification.
