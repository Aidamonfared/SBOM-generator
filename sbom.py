#!/usr/bin/env python3
"""
SBOM (Software Bill of Materials) Generator
Skanner mapper for Python og JavaScript prosjekter og lager en liste over dependencies.
"""

import os
import sys
import json
import csv


def parse_requirements_txt(file_path):
    """
    Parser en requirements.txt fil og henter ut dependencies.
    Returnerer en liste med tupler: (navn, versjon)
    """
    dependencies = []
    
    try:
        # Åpner filen og leser innholdet
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                
                # Hopper over tomme linjer og kommentarer
                if not line or line.startswith('#'):
                    continue
                
                # Hopper over spesielle pip-kommandoer som -e eller git+ installasjonr
                if line.startswith('-') or line.startswith('git+'):
                    continue
                
                # Prøver å finne navn og versjon fra linjen
                name = line
                version = "unknown"
                
                # Sjekker for forskjellige versjonsseparatorer (==, >=, osv.)
                for separator in ['==', '>=', '<=', '~=', '!=', '<', '>']:
                    if separator in line:
                        parts = line.split(separator, 1)
                        name = parts[0].strip()
                        # Fjerner ekstra ting som miljømarkører (;) fra versjonen
                        version = parts[1].strip().split(';')[0].strip()
                        break
                
                dependencies.append((name, version))
    
    except Exception as e:
        # Hvis noe går galt, print en advarsel men fortsett
        print(f"Warning: Could not parse {file_path}: {e}")
    
    return dependencies


def parse_package_json(file_path):
    """
    Parser en package.json fil og henter ut dependencies.
    Returnerer en liste med tupler: (navn, versjon)
    """
    dependencies = []
    
    try:
        # Åpner og leser JSON-filen
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Henter både vanlige dependencies og devDependencies
        deps = data.get('dependencies', {})
        dev_deps = data.get('devDependencies', {})
        
        # Slår sammen begge dictionary-ene til en
        all_deps = {**deps, **dev_deps}
        
        # Legger til hver dependency i listen
        for name, version in all_deps.items():
            dependencies.append((name, version))
    
    except Exception as e:
        print(f"Warning: Could not parse {file_path}: {e}")
    
    return dependencies


def find_repositories(root_dir):
    """
    Finner alle undermapper i root_dir som inneholder requirements.txt eller package.json.
    Returnerer en liste med dictionaries som har info om hvert repository.
    """
    repositories = []
    
    # Sjekker at mappen faktisk eksisterer
    if not os.path.isdir(root_dir):
        print(f"Error: Directory '{root_dir}' does not exist")
        sys.exit(1)
    
    # Lister alle filer og mapper i root directory
    try:
        items = os.listdir(root_dir)
    except PermissionError:
        print(f"Error: Permission denied accessing '{root_dir}'")
        sys.exit(1)
    
    # Går gjennom hver item i mappen
    for item in items:
        item_path = os.path.join(root_dir, item)
        
        # Hopper over hvis det ikke er en mappe
        if not os.path.isdir(item_path):
            continue
        
        # Leter etter requirements.txt (Python-prosjekter)
        requirements_path = os.path.join(item_path, 'requirements.txt')
        if os.path.isfile(requirements_path):
            repositories.append({
                'path': item_path,
                'file': requirements_path,
                'type': 'pip'
            })
        
        # Leter etter package.json (JavaScript-prosjekter)
        package_json_path = os.path.join(item_path, 'package.json')
        if os.path.isfile(package_json_path):
            repositories.append({
                'path': item_path,
                'file': package_json_path,
                'type': 'npm'
            })
    
    return repositories


def generate_sbom(root_dir):
    """
    Genererer SBOM data fra alle repositories i root_dir.
    Returnerer en liste med dictionaries som inneholder dependency-informasjon.
    """
    sbom_entries = []
    
    # Finner alle repositories
    repositories = find_repositories(root_dir)
    
    # Hvis vi ikke fant noen repositories, gi beskjed og returner tom liste
    if not repositories:
        print(f"Warning: No repositories with requirements.txt or package.json found in '{root_dir}'")
        return sbom_entries
    
    print(f"Found {len(repositories)} repositories in '{root_dir}'")
    
    # Går gjennom hvert repository
    for repo in repositories:
        # Parser riktig fil basert på om det er Python eller JavaScript
        if repo['type'] == 'pip':
            dependencies = parse_requirements_txt(repo['file'])
        elif repo['type'] == 'npm':
            dependencies = parse_package_json(repo['file'])
        else:
            continue
        
        # Lager en SBOM entry for hver dependency
        for name, version in dependencies:
            sbom_entries.append({
                'name': name,
                'version': version,
                'type': repo['type'],
                'path': os.path.abspath(repo['file'])  # Full sti til filen
            })
    
    return sbom_entries


def save_csv(sbom_entries, output_path):
    """
    Lagrer SBOM entries til en CSV-fil.
    """
    try:
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            # Definerer kolonnenavn
            fieldnames = ['name', 'version', 'type', 'path']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            
            # Skriver header-raden
            writer.writeheader()
            
            # Skriver hver entry som en rad
            for entry in sbom_entries:
                writer.writerow(entry)
        
        print(f"Saved SBOM in CSV format to '{output_path}'")
    
    except Exception as e:
        print(f"Error: Could not save CSV file: {e}")
        sys.exit(1)


def save_json(sbom_entries, output_path):
    """
    Lagrer SBOM entries til en JSON-fil.
    """
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            # Skriver med indent=2 for fin formatering
            json.dump(sbom_entries, f, indent=2)
        
        print(f"Saved SBOM in JSON format to '{output_path}'")
    
    except Exception as e:
        print(f"Error: Could not save JSON file: {e}")
        sys.exit(1)


def main():
    """
    Hovedfunksjon som kjører SBOM-generatoren.
    """
    # Sjekker at brukeren har gitt nøyaktig ett argument (mappen)
    if len(sys.argv) != 2:
        print("Usage: python3 sbom.py <directory>")
        print("Example: python3 sbom.py /home/alice/code/repos/")
        sys.exit(1)
    
    # Henter mappen fra kommandolinjen
    root_dir = sys.argv[1]
    
    # Genererer SBOM data
    sbom_entries = generate_sbom(root_dir)
    
    # Hvis ingen dependencies ble funnet, avslutt programmet
    if not sbom_entries:
        print("No dependencies found. Exiting.")
        sys.exit(0)
    
    # Lagrer til CSV
    csv_path = os.path.join(root_dir, 'sbom.csv')
    save_csv(sbom_entries, csv_path)
    
    # Lagrer til JSON
    json_path = os.path.join(root_dir, 'sbom.json')
    save_json(sbom_entries, json_path)


# Kjører main-funksjonen når scriptet startes
if __name__ == "__main__":
    main()