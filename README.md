# SBOM Generator

A simple command-line tool to generate Software Bill of Materials (SBOM) from Python and JavaScript projects.

## Requirements

- Python 3.x

## Usage

```bash
python3 sbom.py <directory>
```

**Example:**
```bash
python3 sbom.py /home/alice/code/repos/
```

## How It Works

1. The tool scans the specified directory for subdirectories
2. Each subdirectory is checked for:
   - `requirements.txt` (Python projects)
   - `package.json` (JavaScript projects)
3. Dependencies are extracted from these files
4. Two output files are created in the specified directory:
   - `sbom.csv` - CSV format with columns: name, version, type, path
   - `sbom.json` - JSON format with the same information

## Output Format

### CSV
The CSV file contains the following columns:
- **name**: Dependency name
- **version**: Version specification
- **type**: Either "pip" (Python) or "npm" (JavaScript)
- **path**: Absolute path to the dependency file

### JSON
The JSON file contains an array of objects with the same fields as the CSV.

## Assumptions

- Only direct subdirectories of the provided path are scanned (not recursive)
- For `requirements.txt`: Lines starting with `-` or `git+` are skipped
- For `package.json`: Both `dependencies` and `devDependencies` are included
- If a dependency doesn't have a version specifier, version is marked as "unknown"

## Example Output

```
Found 2 repositories in '/home/alice/code/repos/'
Saved SBOM in CSV format to '/home/alice/code/repos/sbom.csv'
Saved SBOM in JSON format to '/home/alice/code/repos/sbom.json'
```