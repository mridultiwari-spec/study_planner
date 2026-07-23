# users/management/commands/populate_subtopics.py

from django.core.management.base import BaseCommand
from users.models import Chapter, ChapterSubTopic, Subject


class Command(BaseCommand):
    help = 'Populate all sub-topics for all chapters'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting sub-topic population...'))

        subtopics_data = self._get_all_subtopics()

        total_created = 0
        total_skipped = 0

        for chapter_name, subject_name, subtopics in subtopics_data:
            try:
                chapter = Chapter.objects.get(name=chapter_name, subject__name=subject_name)
            except Chapter.DoesNotExist:
                self.stdout.write(self.style.WARNING(f'Chapter "{chapter_name}" not found in {subject_name}'))
                continue

            created_count = 0
            for data in subtopics:
                obj, created = ChapterSubTopic.objects.get_or_create(
                    chapter=chapter,
                    name=data['name'],
                    defaults={
                        'order': data['order'],
                        'difficulty': data.get('difficulty', 'Medium'),
                        'description': data.get('description', ''),
                    }
                )
                if created:
                    created_count += 1

            self.stdout.write(
                self.style.SUCCESS(f'✅ Added {created_count} sub-topics for {chapter.name}')
            )
            total_created += created_count
            total_skipped += len(subtopics) - created_count

        self.stdout.write(
            self.style.SUCCESS(
                f'\n🎉 Population complete! Created: {total_created}, Skipped: {total_skipped}'
            )
        )

    def _get_all_subtopics(self):
        """Return expanded sub-topics for all chapters - hours removed, let AI decide"""
        return [

            # ============================================================
            # PHYSICS (Exact matching chapter names from your DB)
            # ============================================================

            # Chapter 1: Kinematics
            ('Kinematics', 'Physics', [
                {'name': 'Motion in One Dimension', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Distance vs Displacement', 'order': 2, 'difficulty': 'Easy'},
                {'name': 'Speed vs Velocity', 'order': 3, 'difficulty': 'Easy'},
                {'name': 'Acceleration', 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Equations of Motion', 'order': 5, 'difficulty': 'Medium'},
                {'name': 'Graph Interpretation (s-t, v-t, a-t)', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Motion in Two Dimensions', 'order': 7, 'difficulty': 'Hard'},
                {'name': 'Projectile Motion', 'order': 8, 'difficulty': 'Hard'},
                {'name': 'Relative Velocity', 'order': 9, 'difficulty': 'Hard'},
            ]),

            # Chapter 2: Laws of Motion
            ('Laws of Motion', 'Physics', [
                {'name': "Newton's First Law (Inertia)", 'order': 1, 'difficulty': 'Easy'},
                {'name': "Newton's Second Law (F=ma)", 'order': 2, 'difficulty': 'Medium'},
                {'name': "Newton's Third Law (Action-Reaction)", 'order': 3, 'difficulty': 'Easy'},
                {'name': 'Free Body Diagrams (FBD)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Static and Kinetic Friction', 'order': 5, 'difficulty': 'Medium'},
                {'name': 'Circular Motion and Centripetal Force', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Banking of Roads', 'order': 7, 'difficulty': 'Hard'},
                {'name': 'Pseudo Forces', 'order': 8, 'difficulty': 'Hard'},
            ]),

            # Chapter 3: Work, Energy & Power
            ('Work, Energy & Power', 'Physics', [
                {'name': 'Work Done by Constant and Variable Forces', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Kinetic Energy and Work-Energy Theorem', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Potential Energy and Conservative Forces', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Spring Potential Energy', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Conservation of Mechanical Energy', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Power and its Applications', 'order': 6, 'difficulty': 'Easy'},
                {'name': 'Elastic and Inelastic Collisions', 'order': 7, 'difficulty': 'Hard'},
            ]),

            # Chapter 4: Rotational Motion
            ('Rotational Motion', 'Physics', [
                {'name': 'Centre of Mass of a System of Particles', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Torque and Moment of Force', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Angular Momentum and its Conservation', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Moment of Inertia and Radius of Gyration', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Parallel and Perpendicular Axes Theorems', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Rotational Kinetic Energy', 'order': 6, 'difficulty': 'Medium'},
                {'name': 'Rolling Motion and Friction', 'order': 7, 'difficulty': 'Hard'},
                {'name': 'Equations of Rotational Motion', 'order': 8, 'difficulty': 'Medium'},
            ]),

            # Chapter 5: Gravitation
            ('Gravitation', 'Physics', [
                {'name': "Newton's Law of Gravitation", 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Gravitational Field and Potential', 'order': 2, 'difficulty': 'Hard'},
                {'name': "Kepler's Laws of Planetary Motion", 'order': 3, 'difficulty': 'Easy'},
                {'name': 'Variation of g with Altitude and Depth', 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Gravitational Potential Energy', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Orbital and Escape Velocity', 'order': 6, 'difficulty': 'Medium'},
                {'name': 'Geostationary and Polar Satellites', 'order': 7, 'difficulty': 'Easy'},
            ]),

            # Chapter 6: Properties of Matter
            ('Properties of Matter', 'Physics', [
                {'name': 'Elasticity and Stress-Strain Relationship', 'order': 1, 'difficulty': 'Medium'},
                {'name': "Hooke's Law and Young's Modulus", 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Bulk Modulus and Modulus of Rigidity', 'order': 3, 'difficulty': 'Medium'},
                {'name': "Poisson's Ratio", 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Pressure in Fluids and Pascal’s Law', 'order': 5, 'difficulty': 'Easy'},
                {'name': 'Viscosity, Stokes’ Law, and Terminal Velocity', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Surface Tension, Angle of Contact, and Capillarity', 'order': 7, 'difficulty': 'Hard'},
                {'name': 'Bernoulli’s Principle and its Applications', 'order': 8, 'difficulty': 'Hard'},
                {'name': 'Thermal Expansion and Heat Transfer', 'order': 9, 'difficulty': 'Medium'},
            ]),

            # Chapter 7: Thermodynamics
            ('Thermodynamics', 'Physics', [
                {'name': 'Thermal Equilibrium and Zeroth Law', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Heat, Work, and Internal Energy', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'First Law of Thermodynamics', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Thermodynamic Processes (Isobaric, Isochoric, Isothermal, Adiabatic)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Second Law of Thermodynamics', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Carnot Engine and its Efficiency', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Entropy and its Applications', 'order': 7, 'difficulty': 'Hard'},
            ]),

            # Chapter 8: Kinetic Theory of Gases
            ('Kinetic Theory of Gases', 'Physics', [
                {'name': 'Ideal Gas Equation and Laws', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Assumptions of Kinetic Theory of Gases', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Pressure, Kinetic Energy, and Temperature', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'RMS Speed and its Significance', 'order': 4, 'difficulty': 'Easy'},
                {'name': 'Degrees of Freedom and Law of Equipartition of Energy', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Mean Free Path and Collision Frequency', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 9: Oscillations
            ('Oscillations', 'Physics', [
                {'name': 'Simple Harmonic Motion (SHM) and its Equation', 'order': 1, 'difficulty': 'Hard'},
                {'name': 'Energy in SHM', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Simple Pendulum and its Time Period', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Damped and Forced Oscillations, Resonance', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Spring-Mass System', 'order': 5, 'difficulty': 'Medium'},
                {'name': 'SHM and Uniform Circular Motion', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 10: Waves
            ('Waves', 'Physics', [
                {'name': 'Wave Motion and Wave Equation', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Principle of Superposition and Interference', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Standing Waves in Strings and Pipes', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Beats and Doppler Effect', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Transverse and Longitudinal Waves', 'order': 5, 'difficulty': 'Easy'},
                {'name': 'Speed of Wave on a String', 'order': 6, 'difficulty': 'Medium'},
                {'name': 'Sound Waves and Intensity', 'order': 7, 'difficulty': 'Medium'},
            ]),

            # Chapter 11: Electrostatics
            ('Electrostatics', 'Physics', [
                {'name': 'Electric Charge and its Conservation', 'order': 1, 'difficulty': 'Easy'},
                {'name': "Coulomb's Law", 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Electric Field and Electric Field Lines', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Electric Dipole and its Field', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Electric Flux and Gauss’s Law', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Applications of Gauss’s Law', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Electric Potential and Potential Difference', 'order': 7, 'difficulty': 'Hard'},
                {'name': 'Equipotential Surfaces', 'order': 8, 'difficulty': 'Medium'},
                {'name': 'Capacitors and Capacitance', 'order': 9, 'difficulty': 'Hard'},
                {'name': 'Energy Stored in a Capacitor', 'order': 10, 'difficulty': 'Hard'},
                {'name': 'Capacitors in Series and Parallel', 'order': 11, 'difficulty': 'Medium'},
                {'name': 'Dielectrics and Polarization', 'order': 12, 'difficulty': 'Hard'},
            ]),

            # Chapter 12: Current Electricity
            ('Current Electricity', 'Physics', [
                {'name': "Ohm's Law and Electrical Resistance", 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Resistivity and Temperature Dependence', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Series and Parallel Combination of Resistors', 'order': 3, 'difficulty': 'Medium'},
                {'name': "Kirchhoff's Laws (Junction and Loop Rule)", 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Wheatstone Bridge', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Potentiometer and its Applications', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Electrical Power, EMF, and Internal Resistance', 'order': 7, 'difficulty': 'Medium'},
                {'name': 'Combination of Cells in Series and Parallel', 'order': 8, 'difficulty': 'Medium'},
            ]),

            # Chapter 13: Magnetic Effects
            ('Magnetic Effects', 'Physics', [
                {'name': 'Biot-Savart Law and its Applications', 'order': 1, 'difficulty': 'Hard'},
                {'name': "Ampere's Law and its Applications", 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Force on a Moving Charge in Magnetic Field', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Force on a Current-Carrying Conductor', 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Torque on a Current Loop', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Moving Coil Galvanometer', 'order': 6, 'difficulty': 'Medium'},
                {'name': 'Bar Magnet as a Solenoid', 'order': 7, 'difficulty': 'Easy'},
                {'name': "Earth's Magnetism and Magnetic Elements", 'order': 8, 'difficulty': 'Easy'},
                {'name': 'Para, Dia, and Ferromagnetic Materials', 'order': 9, 'difficulty': 'Medium'},
                {'name': 'Hysteresis and Electromagnets', 'order': 10, 'difficulty': 'Hard'},
            ]),

            # Chapter 14: Electromagnetic Induction
            ('Electromagnetic Induction', 'Physics', [
                {'name': "Faraday's Laws of Induction", 'order': 1, 'difficulty': 'Medium'},
                {'name': "Lenz's Law and Conservation of Energy", 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Eddy Currents and their Applications', 'order': 3, 'difficulty': 'Easy'},
                {'name': 'Self and Mutual Inductance', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Motional EMF', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'AC Generator and DC Motor', 'order': 6, 'difficulty': 'Medium'},
            ]),

            # Chapter 15: Alternating Current
            ('Alternating Current', 'Physics', [
                {'name': 'AC Waveforms and RMS Values', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Pure Resistive, Inductive, and Capacitive Circuits', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Series LCR Circuit and Resonance', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Power in AC Circuits and Wattless Current', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Transformer and its Principle', 'order': 5, 'difficulty': 'Medium'},
                {'name': 'Quality Factor and Bandwidth', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 16: Electromagnetic Waves
            ('Electromagnetic Waves', 'Physics', [
                {'name': 'Transverse Nature of EM Waves', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Characteristics of EM Waves', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Electromagnetic Spectrum', 'order': 3, 'difficulty': 'Easy'},
                {'name': 'Applications of EM Waves', 'order': 4, 'difficulty': 'Easy'},
            ]),

            # Chapter 17: Ray Optics
            ('Ray Optics', 'Physics', [
                {'name': 'Reflection of Light and Laws', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Mirror Formula and Magnification', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Refraction of Light and Snell’s Law', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Total Internal Reflection and its Applications', 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Lens Formula and Lens Maker Equation', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Power of a Lens and Combination of Lenses', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Prism and Dispersion of Light', 'order': 7, 'difficulty': 'Medium'},
                {'name': 'Optical Instruments (Microscope, Telescope)', 'order': 8, 'difficulty': 'Hard'},
                {'name': 'Refraction through a Spherical Surface', 'order': 9, 'difficulty': 'Hard'},
            ]),

            # Chapter 18: Wave Optics
            ('Wave Optics', 'Physics', [
                {'name': "Huygens' Principle and Wavefront", 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Interference and Young’s Double Slit Experiment', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Diffraction of Light and Single Slit Pattern', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Resolving Power and Polarization', 'order': 4, 'difficulty': 'Hard'},
                {'name': "Brewster's Law and its Applications", 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Polarization by Reflection and Scattering', 'order': 6, 'difficulty': 'Medium'},
            ]),

            # Chapter 19: Dual Nature of Matter
            ('Dual Nature of Matter', 'Physics', [
                {'name': 'Photoelectric Effect and its Observations', 'order': 1, 'difficulty': 'Medium'},
                {'name': "Einstein's Photoelectric Equation", 'order': 2, 'difficulty': 'Medium'},
                {'name': 'de Broglie Hypothesis and Matter Waves', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Davisson-Germer Experiment', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Wave-Particle Duality', 'order': 5, 'difficulty': 'Easy'},
            ]),

            # Chapter 20: Atomic Structure (Physics)
            ('Atomic Structure', 'Physics', [
                {'name': 'Alpha-Particle Scattering and Rutherford Model', 'order': 1, 'difficulty': 'Easy'},
                {'name': "Bohr's Model of Hydrogen Atom", 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Hydrogen Spectrum and Energy Levels', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'X-rays and their Production', 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Atomic Excitation and Ionization', 'order': 5, 'difficulty': 'Hard'},
            ]),

            # Chapter 21: Nuclear Physics
            ('Nuclear Physics', 'Physics', [
                {'name': 'Radioactivity (Alpha, Beta, Gamma)', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Radioactive Decay Law and Half-Life', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Mass Defect and Binding Energy', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Nuclear Fission and Fusion', 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Nuclear Reactor and its Components', 'order': 5, 'difficulty': 'Hard'},
            ]),

            # Chapter 22: Semiconductors
            ('Semiconductors', 'Physics', [
                {'name': 'Intrinsic and Extrinsic Semiconductors', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'PN Junction Diode and its V-I Characteristics', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Applications of Diodes (Rectifier, LED, Solar Cell)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Zener Diode as a Voltage Regulator', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Transistor and its Characteristics', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Transistor as Amplifier and Oscillator', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Logic Gates (AND, OR, NOT, NAND, NOR)', 'order': 7, 'difficulty': 'Easy'},
            ]),

            # Chapter 23: Communication Systems
            ('Communication Systems', 'Physics', [
                {'name': 'Basic Elements of a Communication System', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Propagation of EM Waves (Sky, Space Waves)', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Modulation (Amplitude and Frequency)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Demodulation and Bandwidth of Signals', 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Satellite Communication', 'order': 5, 'difficulty': 'Easy'},
            ]),

            # ============================================================
            # CHEMISTRY (Exact matching chapter names from your DB)
            # ============================================================

            # Chapter 24: Mole Concept
            ('Mole Concept', 'Chemistry', [
                {'name': 'Atoms and Molecules', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Atomic and Molecular Mass', 'order': 2, 'difficulty': 'Easy'},
                {'name': "Avogadro's Number", 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Mole Calculation', 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Molar Volume', 'order': 5, 'difficulty': 'Easy'},
                {'name': 'Stoichiometry', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Limiting Reagent', 'order': 7, 'difficulty': 'Hard'},
                {'name': 'Percentage Composition', 'order': 8, 'difficulty': 'Medium'},
                {'name': 'Empirical and Molecular Formula', 'order': 9, 'difficulty': 'Medium'},
                {'name': 'Concentration Terms (Molarity, Molality, Normality)', 'order': 10, 'difficulty': 'Hard'},
            ]),

            # Chapter 25: Atomic Structure (Chemistry)
            ('Atomic Structure', 'Chemistry', [
                {'name': 'Discovery of Subatomic Particles', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Rutherford Model', 'order': 2, 'difficulty': 'Easy'},
                {'name': "Bohr's Model", 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Quantum Numbers', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Electronic Configuration', 'order': 5, 'difficulty': 'Hard'},
                {'name': "Hund's Rule", 'order': 6, 'difficulty': 'Medium'},
                {'name': "Pauli's Exclusion Principle", 'order': 7, 'difficulty': 'Easy'},
                {'name': 'Aufbau Principle', 'order': 8, 'difficulty': 'Easy'},
                {'name': 'Shapes of Orbitals (s, p, d)', 'order': 9, 'difficulty': 'Hard'},
            ]),

            # Chapter 26: Periodic Table
            ('Periodic Table', 'Chemistry', [
                {'name': "Mendeleev's Periodic Table", 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Modern Periodic Law', 'order': 2, 'difficulty': 'Easy'},
                {'name': 's, p, d, f Block Elements', 'order': 3, 'difficulty': 'Easy'},
                {'name': 'Periodic Trends (Atomic Radius, IE, EN, EA)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Electronegativity and its Trends', 'order': 5, 'difficulty': 'Medium'},
                {'name': 'Ionization Energy and its Trends', 'order': 6, 'difficulty': 'Medium'},
                {'name': 'Electron Affinity and its Trends', 'order': 7, 'difficulty': 'Medium'},
            ]),

            # Chapter 27: Chemical Bonding
            ('Chemical Bonding', 'Chemistry', [
                {'name': 'Ionic Bonding and Lattice Enthalpy', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Covalent Bonding and Fajan’s Rule', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'VSEPR Theory and Molecular Shapes', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Valence Bond Theory (VBT) and Hybridisation', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Resonance and Dipole Moment', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Molecular Orbital Theory (MOT)', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Hydrogen Bonding and Metallic Bonding', 'order': 7, 'difficulty': 'Medium'},
            ]),

            # Chapter 28: States of Matter
            ('States of Matter', 'Chemistry', [
                {'name': 'Gaseous State and Gas Laws', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Ideal Gas Equation', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Kinetic Theory of Gases', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Liquid State and Surface Tension', 'order': 4, 'difficulty': 'Easy'},
                {'name': 'Solid State and Types of Solids', 'order': 5, 'difficulty': 'Medium'},
                {'name': 'Viscosity and its Applications', 'order': 6, 'difficulty': 'Medium'},
            ]),

            # Chapter 29: Thermodynamics (Chemistry)
            ('Thermodynamics', 'Chemistry', [
                {'name': 'Thermodynamic Terms and Conventions', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'First Law of Thermodynamics', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Enthalpy and Heat Capacity', 'order': 3, 'difficulty': 'Medium'},
                {'name': "Hess's Law of Constant Heat Summation", 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Enthalpy of Formation, Combustion, and Bond Dissociation', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Second Law and Entropy', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Gibbs Free Energy and Spontaneity', 'order': 7, 'difficulty': 'Hard'},
            ]),

            # Chapter 30: Equilibrium
            ('Equilibrium', 'Chemistry', [
                {'name': 'Dynamic Equilibrium (Physical and Chemical)', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Equilibrium Constants (Kp and Kc)', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Application of Equilibrium Constants', 'order': 3, 'difficulty': 'Hard'},
                {'name': "Le Chatelier's Principle", 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Ionic Equilibrium (Acids, Bases, and Salts)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Ionization of Water and pH Scale', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Buffer Solutions and Henderson-Hasselbalch Equation', 'order': 7, 'difficulty': 'Hard'},
                {'name': 'Solubility Product (Ksp) and Common Ion Effect', 'order': 8, 'difficulty': 'Hard'},
            ]),

            # Chapter 31: Redox Reactions
            ('Redox Reactions', 'Chemistry', [
                {'name': 'Oxidation Number and Redox Reactions', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Balancing Redox Reactions', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Electrochemical Series', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Oxidation and Reduction Agents', 'order': 4, 'difficulty': 'Easy'},
                {'name': 'Redox Titrations', 'order': 5, 'difficulty': 'Hard'},
            ]),

            # Chapter 32: Hydrogen
            ('Hydrogen', 'Chemistry', [
                {'name': 'Position of Hydrogen in Periodic Table', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Isotopes of Hydrogen', 'order': 2, 'difficulty': 'Easy'},
                {'name': 'Preparation of Hydrogen', 'order': 3, 'difficulty': 'Easy'},
                {'name': 'Properties of Hydrogen', 'order': 4, 'difficulty': 'Easy'},
                {'name': 'Hydrides and their Types', 'order': 5, 'difficulty': 'Medium'},
                {'name': 'Water and its Properties', 'order': 6, 'difficulty': 'Easy'},
                {'name': 'Hydrogen Peroxide', 'order': 7, 'difficulty': 'Medium'},
                {'name': 'Hard and Soft Water', 'order': 8, 'difficulty': 'Easy'},
            ]),

            # Chapter 33: s-Block Elements
            ('s-Block Elements', 'Chemistry', [
                {'name': 'Alkali Metals (Group 1) - Properties and Trends', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Alkaline Earth Metals (Group 2) - Properties and Trends', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Compounds of s-Block Elements', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Anomalous Behaviour of Lithium and Beryllium', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Industrial Importance of s-Block Elements', 'order': 5, 'difficulty': 'Easy'},
            ]),

            # Chapter 34: p-Block Elements
            ('p-Block Elements', 'Chemistry', [
                {'name': 'Group 13 (Boron Family) - Properties and Compounds', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Group 14 (Carbon Family) - Allotropes and Compounds', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Group 15 (Nitrogen Family) - Nitrogen and its Compounds', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Group 16 (Oxygen Family) - Oxygen and Sulphur Compounds', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Group 17 (Halogens) - Properties and Compounds', 'order': 5, 'difficulty': 'Medium'},
                {'name': 'Group 18 (Noble Gases) - Properties and Uses', 'order': 6, 'difficulty': 'Easy'},
                {'name': 'Interhalogen Compounds', 'order': 7, 'difficulty': 'Medium'},
            ]),

            # Chapter 35: Organic Chemistry Basics
            ('Organic Chemistry Basics', 'Chemistry', [
                {'name': 'Tetravalency of Carbon and Hybridisation', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Classification of Organic Compounds', 'order': 2, 'difficulty': 'Easy'},
                {'name': 'Functional Groups and Homologous Series', 'order': 3, 'difficulty': 'Easy'},
                {'name': 'IUPAC Nomenclature of Organic Compounds', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Isomerism (Structural and Stereoisomerism)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Fission of Covalent Bond and Reaction Intermediates', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Inductive, Electromeric, Resonance, and Hyperconjugation Effects', 'order': 7, 'difficulty': 'Hard'},
                {'name': 'Types of Organic Reactions (Substitution, Addition, Elimination, Rearrangement)', 'order': 8, 'difficulty': 'Hard'},
            ]),

            # Chapter 36: Hydrocarbons
            ('Hydrocarbons', 'Chemistry', [
                {'name': 'Alkanes (Preparation, Properties, and Conformations)', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Alkenes (Preparation, Properties, and Electrophilic Addition)', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Alkynes (Preparation, Properties, and Acidic Character)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Aromatic Hydrocarbons (Structure and Aromaticity)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Electrophilic Substitution in Benzene', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Directive Influence of Functional Groups', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 37: Environmental Chemistry
            ('Environmental Chemistry', 'Chemistry', [
                {'name': 'Environmental Pollution (Air, Water, Soil)', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Green Chemistry and its Principles', 'order': 2, 'difficulty': 'Easy'},
                {'name': 'Ozone Layer Depletion and its Effects', 'order': 3, 'difficulty': 'Easy'},
                {'name': 'Global Warming and Climate Change', 'order': 4, 'difficulty': 'Easy'},
                {'name': 'Waste Management and Recycling', 'order': 5, 'difficulty': 'Easy'},
            ]),

            # Chapter 38: Solid State
            ('Solid State', 'Chemistry', [
                {'name': 'Types of Solids (Crystalline and Amorphous)', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Crystal Lattices and Unit Cells', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Bragg’s Equation and X-ray Diffraction', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Defects in Solids (Point and Line Defects)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Density of a Unit Cell', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Electrical and Magnetic Properties of Solids', 'order': 6, 'difficulty': 'Medium'},
            ]),

            # Chapter 39: Solutions
            ('Solutions', 'Chemistry', [
                {'name': 'Types of Solutions and Concentration Units', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Vapour Pressure and Raoult’s Law', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Ideal and Non-Ideal Solutions', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Colligative Properties (Lowering of Vapour Pressure)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Colligative Properties (Elevation in Boiling Point)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Colligative Properties (Depression in Freezing Point)', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Colligative Properties (Osmotic Pressure)', 'order': 7, 'difficulty': 'Hard'},
                {'name': "Abnormal Molar Masses and van't Hoff Factor", 'order': 8, 'difficulty': 'Hard'},
            ]),

            # Chapter 40: Electrochemistry
            ('Electrochemistry', 'Chemistry', [
                {'name': 'Electrochemical Cells (Galvanic and Electrolytic)', 'order': 1, 'difficulty': 'Hard'},
                {'name': 'Electrode Potential and EMF of a Cell', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Nernst Equation and its Applications', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Conductance in Electrolytic Solutions', 'order': 4, 'difficulty': 'Hard'},
                {'name': "Kohlrausch's Law", 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Batteries (Dry Cell, Lead Accumulator, Fuel Cells)', 'order': 6, 'difficulty': 'Easy'},
                {'name': 'Corrosion and its Prevention', 'order': 7, 'difficulty': 'Easy'},
            ]),

            # Chapter 41: Chemical Kinetics
            ('Chemical Kinetics', 'Chemistry', [
                {'name': 'Rate of Reaction and Factors Affecting Rate', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Order and Molecularity of Reactions', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Rate Law and Rate Constant', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Integrated Rate Laws (Zero and First Order)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Half-Life of Reactions', 'order': 5, 'difficulty': 'Medium'},
                {'name': 'Arrhenius Equation and Activation Energy', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Effect of Catalyst on Reaction Rate', 'order': 7, 'difficulty': 'Easy'},
            ]),

            # Chapter 42: Surface Chemistry
            ('Surface Chemistry', 'Chemistry', [
                {'name': 'Adsorption and its Types (Physisorption and Chemisorption)', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Catalysis and its Types (Homogeneous and Heterogeneous)', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Colloids and their Classification', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Properties of Colloids (Tyndall Effect, Brownian Motion)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Emulsions and their Applications', 'order': 5, 'difficulty': 'Easy'},
                {'name': 'Application of Surface Chemistry', 'order': 6, 'difficulty': 'Easy'},
            ]),

            # Chapter 43: Coordination Compounds
            ('Coordination Compounds', 'Chemistry', [
                {'name': 'Introduction to Coordination Compounds', 'order': 1, 'difficulty': 'Medium'},
                {'name': "Werner's Theory", 'order': 2, 'difficulty': 'Hard'},
                {'name': 'IUPAC Nomenclature of Coordination Compounds', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Isomerism in Coordination Compounds', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Valence Bond Theory (VBT) in Coordination', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Crystal Field Theory (CFT)', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Applications of Coordination Compounds', 'order': 7, 'difficulty': 'Easy'},
            ]),

            # Chapter 44: Haloalkanes
            ('Haloalkanes', 'Chemistry', [
                {'name': 'Nomenclature of Haloalkanes', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Methods of Preparation', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'SN1 and SN2 Reaction Mechanisms', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Reactions of Haloalkanes (Substitution, Elimination)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Grignard Reagents and their Applications', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Uses of Haloalkanes', 'order': 6, 'difficulty': 'Easy'},
            ]),

            # Chapter 45: Alcohols, Phenols, Ethers
            ('Alcohols, Phenols, Ethers', 'Chemistry', [
                {'name': 'Classification and Nomenclature', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Methods of Preparation of Alcohols', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Reactions of Alcohols (Dehydration, Oxidation)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Phenols and their Acidic Nature', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Reactions of Phenols (Electrophilic Substitution)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Ethers and their Preparation', 'order': 6, 'difficulty': 'Medium'},
                {'name': 'Reactions of Ethers', 'order': 7, 'difficulty': 'Hard'},
            ]),

            # Chapter 46: Aldehydes, Ketones
            ('Aldehydes, Ketones', 'Chemistry', [
                {'name': 'Nomenclature of Carbonyl Compounds', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Methods of Preparation', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Nucleophilic Addition Reactions', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Reactions of Aldehydes and Ketones', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Oxidation and Reduction of Carbonyl Compounds', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Tests for Aldehydes and Ketones', 'order': 6, 'difficulty': 'Medium'},
            ]),

            # Chapter 47: Carboxylic Acids
            ('Carboxylic Acids', 'Chemistry', [
                {'name': 'Nomenclature of Carboxylic Acids', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Methods of Preparation', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Acidity of Carboxylic Acids', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Reactions of Carboxylic Acids', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Derivatives of Carboxylic Acids (Acid Chlorides, Esters, Amides)', 'order': 5, 'difficulty': 'Hard'},
            ]),

            # Chapter 48: Amines
            ('Amines', 'Chemistry', [
                {'name': 'Classification and Nomenclature of Amines', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Methods of Preparation', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Basicity of Amines', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Reactions of Amines (Alkylation, Acylation)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Diazonium Salts and their Reactions', 'order': 5, 'difficulty': 'Hard'},
            ]),

            # Chapter 49: Biomolecules
            ('Biomolecules', 'Chemistry', [
                {'name': 'Carbohydrates (Classification and Structures)', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Glucose and Fructose (Structure and Properties)', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Proteins (Amino Acids, Peptide Bond, and Structure)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Enzymes and their Functions', 'order': 4, 'difficulty': 'Easy'},
                {'name': 'Vitamins (Classification and Functions)', 'order': 5, 'difficulty': 'Easy'},
                {'name': 'Nucleic Acids (DNA and RNA)', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 50: Polymers
            ('Polymers', 'Chemistry', [
                {'name': 'Classification of Polymers', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Mechanism of Polymerization', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Important Synthetic and Natural Polymers', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Biodegradable Polymers and their Uses', 'order': 4, 'difficulty': 'Easy'},
            ]),

            # Chapter 51: Chemistry in Everyday Life
            ('Chemistry in Everyday Life', 'Chemistry', [
                {'name': 'Drugs and their Classification', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Soaps and Detergents (Chemistry and Mechanism)', 'order': 2, 'difficulty': 'Easy'},
                {'name': 'Food Additives and Preservatives', 'order': 3, 'difficulty': 'Easy'},
                {'name': 'Cosmetics and their Chemistry', 'order': 4, 'difficulty': 'Easy'},
                {'name': 'Dyes and Pigments', 'order': 5, 'difficulty': 'Easy'},
                {'name': 'Pesticides and their Applications', 'order': 6, 'difficulty': 'Easy'},
            ]),

            # ============================================================
            # MATHEMATICS (Exact matching chapter names from your DB)
            # ============================================================

            # Chapter 52: Sets & Relations
            ('Sets & Relations', 'Mathematics', [
                {'name': 'Sets and their Representation', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Set Operations (Union, Intersection, Complement)', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Venn Diagrams', 'order': 3, 'difficulty': 'Easy'},
                {'name': 'Relations and Types of Relations', 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Functions and Types of Functions', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Composition of Functions and Invertible Functions', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 53: Complex Numbers
            ('Complex Numbers', 'Mathematics', [
                {'name': 'Introduction to Complex Numbers and Argand Plane', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Modulus and Conjugate of Complex Numbers', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Algebra of Complex Numbers', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Polar and Euler’s Form of Complex Numbers', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'De Moivre’s Theorem and its Applications', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Cube Roots of Unity', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 54: Quadratic Equations
            ('Quadratic Equations', 'Mathematics', [
                {'name': 'Quadratic Equations and Nature of Roots', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Sum and Product of Roots', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Formation of Quadratic Equations', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Inequalities (Quadratic and Rational)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Quadratic in Two Variables', 'order': 5, 'difficulty': 'Hard'},
            ]),

            # Chapter 55: Permutations & Combinations
            ('Permutations & Combinations', 'Mathematics', [
                {'name': 'Fundamental Principle of Counting', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Factorial Notation', 'order': 2, 'difficulty': 'Easy'},
                {'name': 'Permutations and its Applications', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Combinations and its Applications', 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Circular Permutations', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Inclusion-Exclusion Principle', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 56: Binomial Theorem
            ('Binomial Theorem', 'Mathematics', [
                {'name': 'Binomial Theorem for Positive Integral Index', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'General Term and Middle Term', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Coefficient of x^n', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Multinomial Theorem', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Applications of Binomial Theorem', 'order': 5, 'difficulty': 'Hard'},
            ]),

            # Chapter 57: Sequences & Series
            ('Sequences & Series', 'Mathematics', [
                {'name': 'Arithmetic Progression (AP)', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Geometric Progression (GP)', 'order': 2, 'difficulty': 'Easy'},
                {'name': 'Harmonic Progression (HP)', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Sum of n Terms of AP, GP', 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Arithmetico-Geometric Series', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Infinite Series and its Convergence', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 58: Matrices & Determinants
            ('Matrices & Determinants', 'Mathematics', [
                {'name': 'Types of Matrices and Matrix Operations', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Transpose, Symmetric, and Skew-Symmetric Matrices', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Adjoint and Inverse of a Matrix', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Determinants and their Properties', 'order': 4, 'difficulty': 'Hard'},
                {'name': "Cramer's Rule and Applications", 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Solving Linear Equations using Matrices', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Eigenvalues and Eigenvectors', 'order': 7, 'difficulty': 'Hard'},
            ]),

            # Chapter 59: Trigonometry
            ('Trigonometry', 'Mathematics', [
                {'name': 'Trigonometric Functions and Identities', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Compound Angles', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Multiple and Sub-multiple Angles', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Trigonometric Equations', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Inverse Trigonometric Functions', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Applications of Trigonometry (Height & Distance)', 'order': 6, 'difficulty': 'Medium'},
            ]),

            # Chapter 60: Coordinate Geometry
            ('Coordinate Geometry', 'Mathematics', [
                {'name': 'Cartesian Coordinates and Distance Formula', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Section Formula and Area of Triangle', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Straight Lines and their Equations', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Angle between Lines and Distance from a Point', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Circles (Standard and General Form)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Parabola, Ellipse, and Hyperbola', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Properties of Conics', 'order': 7, 'difficulty': 'Hard'},
                {'name': 'Tangent and Normal to Conics', 'order': 8, 'difficulty': 'Hard'},
            ]),

            # Chapter 61: Straight Lines
            ('Straight Lines', 'Mathematics', [
                {'name': 'Slope of a Line and its Equation', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Standard Forms of Equation of a Line', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Angle between Two Lines', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Distance from a Point to a Line', 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Pairs of Lines', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Family of Lines', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 62: Conic Sections
            ('Conic Sections', 'Mathematics', [
                {'name': 'Circle', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Parabola', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Ellipse', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Hyperbola', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Properties of Conics', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Tangent and Normal to Conics', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Chord of Contact', 'order': 7, 'difficulty': 'Hard'},
            ]),

            # Chapter 63: 3D Geometry
            ('3D Geometry', 'Mathematics', [
                {'name': 'Coordinates in Space and Distance Formula', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Direction Cosines and Direction Ratios', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Equation of a Line in 3D', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Angle between Lines and Skew Lines', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Equation of a Plane and its Forms', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Angle between Planes and Line-Plane Angle', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Shortest Distance between Skew Lines', 'order': 7, 'difficulty': 'Hard'},
            ]),

            # Chapter 64: Vector Algebra
            ('Vector Algebra', 'Mathematics', [
                {'name': 'Vectors and Scalars - Representation', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Addition of Vectors and Properties', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Dot Product and its Applications', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Cross Product and its Applications', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Scalar Triple Product and Vector Triple Product', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Applications of Vectors', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 65: Limits
            ('Limits', 'Mathematics', [
                {'name': 'Concept of Limits', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Evaluating Limits using Algebraic Methods', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Limits using Expansion', 'order': 3, 'difficulty': 'Hard'},
                {'name': "L'Hôpital's Rule", 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Sequential and Infinite Limits', 'order': 5, 'difficulty': 'Hard'},
            ]),

            # Chapter 66: Continuity
            ('Continuity', 'Mathematics', [
                {'name': 'Continuity Definition', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Types of Discontinuity', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Continuity in Intervals', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Differentiability', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Relation between Continuity and Differentiability', 'order': 5, 'difficulty': 'Hard'},
            ]),

            # Chapter 67: Differentiation
            ('Differentiation', 'Mathematics', [
                {'name': 'Derivative Definition', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Differentiation Rules', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Chain Rule', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Implicit Differentiation', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Logarithmic Differentiation', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Higher Order Derivatives', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Partial Differentiation', 'order': 7, 'difficulty': 'Hard'},
            ]),

            # Chapter 68: Applications of Derivatives
            ('Applications of Derivatives', 'Mathematics', [
                {'name': 'Rate of Change', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Increasing and Decreasing Functions', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Tangents and Normals', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Maxima and Minima', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Approximations', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Mean Value Theorems', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 69: Integration
            ('Integration', 'Mathematics', [
                {'name': 'Integration as Anti-derivative', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Standard Integrals', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Methods of Integration', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Integration by Parts', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Partial Fractions', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Trigonometric Substitutions', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Special Integrals', 'order': 7, 'difficulty': 'Hard'},
            ]),

            # Chapter 70: Definite Integration
            ('Definite Integration', 'Mathematics', [
                {'name': 'Definite Integral Properties', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Fundamental Theorem of Calculus', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Integration as Limit of Sum', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Areas under Curves', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Improper Integrals', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Application of Definite Integrals', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 71: Differential Equations
            ('Differential Equations', 'Mathematics', [
                {'name': 'Order and Degree of Differential Equations', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Formation of Differential Equations', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Solution by Variable Separable Method', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Homogeneous Differential Equations', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Linear Differential Equations (First Order)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Applications of Differential Equations', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 72: Probability
            ('Probability', 'Mathematics', [
                {'name': 'Basic Probability', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Addition and Multiplication Theorems', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Conditional Probability', 'order': 3, 'difficulty': 'Hard'},
                {'name': "Bayes' Theorem", 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Random Variables and Probability Distributions', 'order': 5, 'difficulty': 'Hard'},
            ]),

            # Chapter 73: Statistics
            ('Statistics', 'Mathematics', [
                {'name': 'Measures of Central Tendency', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Mean, Median, Mode', 'order': 2, 'difficulty': 'Easy'},
                {'name': 'Measures of Dispersion', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Variance and Standard Deviation', 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Regression Analysis', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Correlation', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 74: Mathematical Reasoning
            ('Mathematical Reasoning', 'Mathematics', [
                {'name': 'Statements and Logical Connectives', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Truth Tables', 'order': 2, 'difficulty': 'Easy'},
                {'name': 'Validity of Arguments', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Quantifiers', 'order': 4, 'difficulty': 'Medium'},
            ]),

            # ============================================================
            # BIOLOGY (Exact matching chapter names from your DB)
            # ============================================================

            # Chapter 75: Plant Physiology
            ('Plant Physiology', 'Biology', [
                {'name': 'Photosynthesis (Site and Pigments)', 'order': 1, 'difficulty': 'Hard'},
                {'name': 'Photosynthesis (Photochemical and Biosynthetic Phases)', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Photosynthesis (Cyclic and Non-cyclic Photophosphorylation)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Chemiosmotic Hypothesis and C3/C4 Pathways', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Photorespiration and Factors Affecting Photosynthesis', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Respiration in Plants (Glycolysis, Fermentation, TCA Cycle)', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Electron Transport System and ATP Generation', 'order': 7, 'difficulty': 'Hard'},
                {'name': 'Plant Growth and Development (Phases and Conditions)', 'order': 8, 'difficulty': 'Medium'},
                {'name': 'Plant Growth Regulators (Auxin, Gibberellin, Cytokinin, Ethylene, ABA)', 'order': 9, 'difficulty': 'Hard'},
                {'name': 'Seed Germination and Photoperiodism', 'order': 10, 'difficulty': 'Medium'},
                {'name': 'Mineral Nutrition in Plants', 'order': 11, 'difficulty': 'Medium'},
                {'name': 'Transport in Plants (Xylem and Phloem)', 'order': 12, 'difficulty': 'Hard'},
            ]),

            # Chapter 76: Plant Anatomy
            ('Plant Anatomy', 'Biology', [
                {'name': 'Plant Tissues (Meristematic and Permanent)', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Simple Tissues (Parenchyma, Collenchyma, Sclerenchyma)', 'order': 2, 'difficulty': 'Easy'},
                {'name': 'Complex Tissues (Xylem and Phloem)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Root Anatomy (Monocot and Dicot)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Stem Anatomy (Monocot and Dicot)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Leaf Anatomy (Monocot and Dicot)', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Secondary Growth in Plants', 'order': 7, 'difficulty': 'Hard'},
            ]),

            # Chapter 77: Plant Morphology
            ('Plant Morphology', 'Biology', [
                {'name': 'Root System (Types and Modifications)', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Shoot System (Stem and its Modifications)', 'order': 2, 'difficulty': 'Easy'},
                {'name': 'Leaf Morphology (Types, Venation, Phyllotaxy)', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Flower Morphology (Parts and Arrangement)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Fruit Morphology (Types and Structure)', 'order': 5, 'difficulty': 'Medium'},
                {'name': 'Seed Morphology (Structure and Germination)', 'order': 6, 'difficulty': 'Medium'},
                {'name': 'Inflorescence Types', 'order': 7, 'difficulty': 'Hard'},
            ]),

            # Chapter 78: Plant Taxonomy
            ('Plant Taxonomy', 'Biology', [
                {'name': 'Classification Systems (Artificial, Natural, Phylogenetic)', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Binomial Nomenclature (Rules and Significance)', 'order': 2, 'difficulty': 'Easy'},
                {'name': 'Taxonomic Hierarchy (Kingdom to Species)', 'order': 3, 'difficulty': 'Easy'},
                {'name': 'Plant Families (Solanaceae, Fabaceae, Liliaceae)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Identification of Plants (Keys and Herbarium)', 'order': 5, 'difficulty': 'Hard'},
            ]),

            # Chapter 79: Cell Biology
            ('Cell Biology', 'Biology', [
                {'name': 'Cell Theory and Cell as Basic Unit', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Prokaryotic and Eukaryotic Cells', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Cell Membrane and Cell Wall', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Cell Organelles (ER, Golgi, Lysosomes, Vacuoles)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Cell Organelles (Mitochondria, Plastids, Ribosomes)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Cytoskeleton, Cilia, Flagella, Centrioles', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Nucleus and Chromatin', 'order': 7, 'difficulty': 'Medium'},
                {'name': 'Cell Cycle and its Phases', 'order': 8, 'difficulty': 'Medium'},
                {'name': 'Mitosis and its Significance', 'order': 9, 'difficulty': 'Hard'},
                {'name': 'Meiosis and its Significance', 'order': 10, 'difficulty': 'Hard'},
                {'name': 'Cell Signaling', 'order': 11, 'difficulty': 'Hard'},
            ]),

            # Chapter 80: Genetics
            ('Genetics', 'Biology', [
                {'name': 'Mendelian Inheritance (Laws of Inheritance)', 'order': 1, 'difficulty': 'Hard'},
                {'name': 'Deviations from Mendelism (Incomplete Dominance, Co-dominance, Multiple Alleles, Pleiotropy)', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Chromosomal Theory of Inheritance and Linkage', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Sex Determination (XX-XY, XO, ZW, Haplo-Diploid)', 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Sex-Linked Inheritance (Haemophilia, Colour Blindness)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Mendelian and Chromosomal Disorders', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'DNA as Genetic Material (Experiments)', 'order': 7, 'difficulty': 'Hard'},
                {'name': 'Structure of DNA and RNA', 'order': 8, 'difficulty': 'Hard'},
                {'name': 'DNA Replication and its Mechanism', 'order': 9, 'difficulty': 'Hard'},
                {'name': 'Transcription, Genetic Code, and Translation', 'order': 10, 'difficulty': 'Hard'},
                {'name': 'Gene Expression and Regulation (Lac Operon)', 'order': 11, 'difficulty': 'Hard'},
                {'name': 'Human Genome Project and DNA Fingerprinting', 'order': 12, 'difficulty': 'Hard'},
            ]),

            # Chapter 81: Molecular Biology
            ('Molecular Biology', 'Biology', [
                {'name': 'Structure of DNA (Double Helix)', 'order': 1, 'difficulty': 'Hard'},
                {'name': 'DNA Replication (Enzymes and Mechanism)', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Transcription (RNA Synthesis)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Translation (Protein Synthesis)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Central Dogma of Molecular Biology', 'order': 5, 'difficulty': 'Medium'},
                {'name': 'Gene Regulation (Lac Operon)', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'RNA Processing and Splicing', 'order': 7, 'difficulty': 'Hard'},
            ]),

            # Chapter 82: Evolution
            ('Evolution', 'Biology', [
                {'name': "Darwin's Theory of Evolution", 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Natural Selection and its Types', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Evidence of Evolution (Fossils, Embryology, Comparative Anatomy)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Speciation and its Types', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Human Evolution', 'order': 5, 'difficulty': 'Easy'},
                {'name': 'Evolutionary Mechanisms (Mutation, Gene Flow, Genetic Drift)', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Hardy-Weinberg Principle', 'order': 7, 'difficulty': 'Hard'},
                {'name': 'Adaptive Radiation', 'order': 8, 'difficulty': 'Hard'},
            ]),

            # Chapter 83: Ecology & Environment
            ('Ecology & Environment', 'Biology', [
                {'name': 'Ecosystem Structure (Components and Function)', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Energy Flow and Ecological Pyramids', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Biogeochemical Cycles (Carbon, Nitrogen, Phosphorus)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Population Ecology (Attributes and Growth)', 'order': 4, 'difficulty': 'Medium'},
                {'name': 'Community Ecology (Interactions and Succession)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Ecological Succession', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Environmental Issues (Pollution, Climate Change)', 'order': 7, 'difficulty': 'Easy'},
                {'name': 'Population Interactions (Mutualism, Competition, Predation, Parasitism)', 'order': 8, 'difficulty': 'Hard'},
            ]),

            # Chapter 84: Biodiversity & Conservation
            ('Biodiversity & Conservation', 'Biology', [
                {'name': 'Levels of Biodiversity (Genetic, Species, Ecosystem)', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Biodiversity Hotspots', 'order': 2, 'difficulty': 'Easy'},
                {'name': 'Conservation Strategies (In-situ and Ex-situ)', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Protected Areas (National Parks, Sanctuaries, Biosphere Reserves)', 'order': 4, 'difficulty': 'Easy'},
                {'name': 'IUCN and Red List', 'order': 5, 'difficulty': 'Easy'},
                {'name': 'Sustainable Development', 'order': 6, 'difficulty': 'Easy'},
            ]),

            # Chapter 85: Human Physiology
            ('Human Physiology', 'Biology', [
                {'name': 'Digestive System (Structure and Function)', 'order': 1, 'difficulty': 'Hard'},
                {'name': 'Respiratory System (Structure and Mechanism)', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Transport of Gases and Respiratory Volumes', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Circulatory System (Heart and Blood Vessels)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Cardiac Cycle, ECG, and Double Circulation', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Blood and its Components', 'order': 6, 'difficulty': 'Medium'},
                {'name': 'Blood Groups and Coagulation', 'order': 7, 'difficulty': 'Hard'},
                {'name': 'Excretory System (Kidney Structure and Function)', 'order': 8, 'difficulty': 'Hard'},
                {'name': 'Urine Formation and Osmoregulation', 'order': 9, 'difficulty': 'Hard'},
                {'name': 'Regulation of Kidney Function', 'order': 10, 'difficulty': 'Hard'},
                {'name': 'Nervous System (Neuron, CNS, PNS, ANS)', 'order': 11, 'difficulty': 'Hard'},
                {'name': 'Generation and Conduction of Nerve Impulse', 'order': 12, 'difficulty': 'Hard'},
                {'name': 'Muscular System (Muscle Contraction)', 'order': 13, 'difficulty': 'Hard'},
                {'name': 'Skeletal System (Structure and Function)', 'order': 14, 'difficulty': 'Medium'},
                {'name': 'Endocrine System (Glands and Hormones)', 'order': 15, 'difficulty': 'Hard'},
                {'name': 'Mechanism of Hormone Action', 'order': 16, 'difficulty': 'Hard'},
            ]),

            # Chapter 86: Animal Physiology
            ('Animal Physiology', 'Biology', [
                {'name': 'Comparative Physiology (Types and Functions)', 'order': 1, 'difficulty': 'Hard'},
                {'name': 'Osmoregulation in Animals', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Thermoregulation in Animals', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Hormonal Control in Animals', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Physiological Adaptations', 'order': 5, 'difficulty': 'Hard'},
            ]),

            # Chapter 87: Animal Anatomy
            ('Animal Anatomy', 'Biology', [
                {'name': 'Tissue Types (Epithelial, Connective, Muscular, Nervous)', 'order': 1, 'difficulty': 'Hard'},
                {'name': 'Epithelial Tissue (Types and Functions)', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Connective Tissue (Types and Functions)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Muscle Tissue (Types and Functions)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Nervous Tissue (Neurons and Neuroglia)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Organ Systems (Structure and Function)', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 88: Animal Classification
            ('Animal Classification', 'Biology', [
                {'name': 'Kingdom Animalia (Classification and Characteristics)', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Phylum Porifera (Sponges)', 'order': 2, 'difficulty': 'Easy'},
                {'name': 'Phylum Cnidaria (Coelenterates)', 'order': 3, 'difficulty': 'Easy'},
                {'name': 'Phylum Annelida (Segmented Worms)', 'order': 4, 'difficulty': 'Easy'},
                {'name': 'Phylum Arthropoda (Insects and Crustaceans)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Phylum Chordata (Characteristics and Classification)', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Class Mammalia (Characteristics and Examples)', 'order': 7, 'difficulty': 'Medium'},
                {'name': 'Class Aves (Birds)', 'order': 8, 'difficulty': 'Medium'},
                {'name': 'Class Reptilia (Reptiles)', 'order': 9, 'difficulty': 'Medium'},
                {'name': 'Class Amphibia (Amphibians)', 'order': 10, 'difficulty': 'Medium'},
                {'name': 'Class Pisces (Fishes)', 'order': 11, 'difficulty': 'Medium'},
            ]),

            # Chapter 89: Human Health & Disease
            ('Human Health & Disease', 'Biology', [
                {'name': 'Types of Diseases (Infectious and Non-infectious)', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Infectious Diseases (Bacterial, Viral, Fungal, Protozoan)', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Non-infectious Diseases (Diabetes, Cancer, Heart Disease)', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Immune System (Components and Function)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Cancer (Types and Causes)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'AIDS (HIV and Transmission)', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Disease Prevention (Vaccination and Hygiene)', 'order': 7, 'difficulty': 'Easy'},
                {'name': 'Drug and Alcohol Abuse', 'order': 8, 'difficulty': 'Medium'},
            ]),

            # Chapter 90: Immunology
            ('Immunology', 'Biology', [
                {'name': 'Innate Immunity (Non-specific Defense)', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Adaptive Immunity (Specific Defense)', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Antibodies (Structure and Function)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Vaccination and Immunization', 'order': 4, 'difficulty': 'Easy'},
                {'name': 'Allergies and Hypersensitivity', 'order': 5, 'difficulty': 'Easy'},
                {'name': 'Autoimmune Diseases', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Immune System Disorders', 'order': 7, 'difficulty': 'Hard'},
            ]),

            # Chapter 91: Endocrinology
            ('Endocrinology', 'Biology', [
                {'name': 'Endocrine Glands (Types and Functions)', 'order': 1, 'difficulty': 'Easy'},
                {'name': 'Hormone Function (Mechanism and Regulation)', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Pituitary Gland (Master Gland)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Thyroid Gland (Thyroxine and Regulation)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Adrenal Gland (Adrenaline and Cortisol)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Pancreas (Insulin and Glucagon)', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Reproductive Hormones (Testosterone and Estrogen)', 'order': 7, 'difficulty': 'Hard'},
                {'name': 'Endocrine Disorders', 'order': 8, 'difficulty': 'Hard'},
            ]),

            # Chapter 92: Reproductive Biology
            ('Reproductive Biology', 'Biology', [
                {'name': 'Male Reproductive System (Structure and Function)', 'order': 1, 'difficulty': 'Hard'},
                {'name': 'Female Reproductive System (Structure and Function)', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Gametogenesis (Spermatogenesis and Oogenesis)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Menstrual Cycle (Phases and Hormonal Regulation)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Fertilization (Process and Development)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Pregnancy and Embryonic Development', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Contraception (Methods and Mechanisms)', 'order': 7, 'difficulty': 'Easy'},
                {'name': 'Reproductive Health and STDs', 'order': 8, 'difficulty': 'Medium'},
            ]),

            # Chapter 93: Developmental Biology
            ('Developmental Biology', 'Biology', [
                {'name': 'Embryonic Development (Stages and Processes)', 'order': 1, 'difficulty': 'Hard'},
                {'name': 'Gastrulation (Process and Significance)', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Organogenesis (Organ Development)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Developmental Mechanisms (Signaling and Regulation)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Stem Cells (Types and Applications)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Regeneration (Process and Examples)', 'order': 6, 'difficulty': 'Hard'},
            ]),

            # Chapter 94: Biotechnology
            ('Biotechnology', 'Biology', [
                {'name': 'Genetic Engineering (Principles and Techniques)', 'order': 1, 'difficulty': 'Hard'},
                {'name': 'Recombinant DNA Technology (Process and Applications)', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'PCR (Polymerase Chain Reaction)', 'order': 3, 'difficulty': 'Hard'},
                {'name': 'Electrophoresis (Gel Electrophoresis)', 'order': 4, 'difficulty': 'Hard'},
                {'name': 'Biotech Applications (Medicine, Agriculture)', 'order': 5, 'difficulty': 'Medium'},
                {'name': 'Biotechnology in Medicine (Gene Therapy, Vaccines)', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Biotechnology in Agriculture (GMOs, Bt Crops)', 'order': 7, 'difficulty': 'Hard'},
                {'name': 'Ethical Issues in Biotechnology', 'order': 8, 'difficulty': 'Easy'},
            ]),

            # Chapter 95: Microbiology
            ('Microbiology', 'Biology', [
                {'name': 'Bacteria (Structure, Types, and Classification)', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Viruses (Structure, Types, and Reproduction)', 'order': 2, 'difficulty': 'Hard'},
                {'name': 'Fungi (Structure, Types, and Reproduction)', 'order': 3, 'difficulty': 'Easy'},
                {'name': 'Protozoa (Structure, Types, and Classification)', 'order': 4, 'difficulty': 'Easy'},
                {'name': 'Microbial Physiology (Growth and Metabolism)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Microbial Genetics (Gene Transfer)', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Industrial Microbiology (Applications)', 'order': 7, 'difficulty': 'Medium'},
            ]),

            # Chapter 96: Applied Biology
            ('Applied Biology', 'Biology', [
                {'name': 'Bioprocessing (Techniques and Applications)', 'order': 1, 'difficulty': 'Medium'},
                {'name': 'Biosensors (Types and Applications)', 'order': 2, 'difficulty': 'Medium'},
                {'name': 'Bioremediation (Process and Applications)', 'order': 3, 'difficulty': 'Medium'},
                {'name': 'Biofuels (Types and Production)', 'order': 4, 'difficulty': 'Easy'},
                {'name': 'Biomedical Applications (Diagnostics and Therapeutics)', 'order': 5, 'difficulty': 'Hard'},
                {'name': 'Bioinformatics (Tools and Applications)', 'order': 6, 'difficulty': 'Hard'},
                {'name': 'Future of Biology (Emerging Fields)', 'order': 7, 'difficulty': 'Easy'},
            ]),
        ]