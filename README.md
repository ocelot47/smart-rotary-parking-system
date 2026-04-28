# Smart Circular Parking System

This repository contains a graduation-style smart parking project that combines **license plate recognition**, **parking slot management**, and **ESP32-based motor control** for a circular multi-floor parking model.

## Project Overview

The system is designed to automate the full parking workflow:

- Detect and read license plates from camera streams.
- Assign vehicles to available slots.
- Generate/track parking tickets and QR-based retrieval flow.
- Control lift/slot movement using ESP32 + stepper motors + servo.
- Provide desktop/web interfaces for monitoring and operation.

## Demo Images

### 1) Physical Prototype
![Physical prototype of the circular parking model](image/pic1.jpeg)
A real hardware prototype of the circular parking tower with electronics, motor drivers, and wiring during integration/testing.

### 2) Camera + Plate Recognition Screen
![Camera detection interface](image/pic2.jpeg)
Main camera tab of the desktop app where operators start/stop camera feed and monitor plate recognition status.

### 3) UART Motor Control Screen
![UART control interface](image/pic3.jpeg)
Low-level control panel for serial communication (UART), motor jogging, predefined positions, and servo commands.

### 4) Successful Plate Detection Example
![Detected plate and assignment](image/pic4.jpeg)
Example of a recognized plate and successful assignment to a parking location with system confirmation.

### 5) Mobile Ticket Retrieval Page
![Mobile ticket page](image/pic5.jpeg)
Mobile web ticket view showing plate number, check-in time, parking position, estimated fee, and vehicle retrieval action.

### 6) ESP32 Wiring Diagram
![ESP32 wiring with DRV8825 and servo](image/8.2-45V.png)
Hardware wiring reference: ESP32 connected to two DRV8825 stepper drivers and one MG90S servo for lift/pallet movement.

## Repository Structure

- `code/ParkingLot/`: Main integrated application (GUI, Flask backend, ESP32 firmware, setup docs).
- `parkinglot/`: Additional runtime/testing environment, templates, datasets, and training outputs.
- `filesSTL/`: 3D model files (`.stl`) for mechanical components.
- `image/`: Demo screenshots and hardware illustrations used in this README.

## Tech Stack

- **Software**: Python, Flask, Tkinter, SQLite
- **AI/CV**: YOLOv8 for license plate detection
- **Embedded/Hardware**: ESP32, DRV8825, stepper motors, MG90S servo
- **Frontend**: HTML/CSS templates for user ticket/lookup pages

## Note

This project is intended for research/education and prototype demonstration of an automated parking workflow.
