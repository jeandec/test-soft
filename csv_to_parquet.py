#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Service de conversion CSV vers Parquet avec Polars
"""

import os
import glob
import polars as pl
from pathlib import Path
from typing import Optional, List
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class CSVToParquetConverter:
    """Service pour convertir des fichiers CSV en format Parquet avec Polars"""
    
    def __init__(self, input_dir: str = ".", output_dir: Optional[str] = None):
        """
        Initialise le convertisseur
        
        Args:
            input_dir: Répertoire contenant les fichiers CSV
            output_dir: Répertoire de sortie pour les fichiers Parquet (par défaut: input_dir/parquet)
        """
        self.input_dir = Path(input_dir)
        if output_dir is None:
            self.output_dir = self.input_dir / "parquet"
        else:
            self.output_dir = Path(output_dir)
        
        # Créer le répertoire de sortie s'il n'existe pas
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def convert_file(self, csv_path: Path) -> Optional[Path]:
        """
        Convertit un fichier CSV en Parquet
        
        Args:
            csv_path: Chemin vers le fichier CSV
            
        Returns:
            Chemin vers le fichier Parquet créé, ou None en cas d'erreur
        """
        try:
            logger.info(f"Conversion de {csv_path.name}...")
            
            # Lire le CSV avec Polars
            # On garde tous les types comme string pour préserver les incohérences
            df = pl.read_csv(
                csv_path,
                encoding='utf8',
                infer_schema_length=0,  # Ne pas inférer les types, tout en string
                null_values=[],  # Ne pas traiter de valeurs comme null
                ignore_errors=False
            )
            
            # Convertir toutes les colonnes en string pour préserver les formats
            df = df.with_columns([
                pl.col(col).cast(pl.Utf8).alias(col)
                for col in df.columns
            ])
            
            # Nom du fichier de sortie
            parquet_filename = csv_path.stem + ".parquet"
            parquet_path = self.output_dir / parquet_filename
            
            # Convertir en Parquet avec compression snappy
            df.write_parquet(
                parquet_path,
                compression='snappy'  # Compression rapide
            )
            
            logger.info(f"✓ {csv_path.name} → {parquet_filename} ({len(df)} lignes)")
            return parquet_path
            
        except Exception as e:
            logger.error(f"Erreur lors de la conversion de {csv_path.name}: {e}")
            return None
    
    def convert_all(self, pattern: str = "*.csv") -> List[Path]:
        """
        Convertit tous les fichiers CSV correspondant au pattern
        
        Args:
            pattern: Pattern de recherche (par défaut: "*.csv")
            
        Returns:
            Liste des fichiers Parquet créés
        """
        csv_files = list(self.input_dir.glob(pattern))
        
        if not csv_files:
            logger.warning(f"Aucun fichier CSV trouvé avec le pattern '{pattern}' dans {self.input_dir}")
            return []
        
        logger.info(f"Trouvé {len(csv_files)} fichier(s) CSV à convertir")
        
        converted_files = []
        for csv_file in csv_files:
            parquet_file = self.convert_file(csv_file)
            if parquet_file:
                converted_files.append(parquet_file)
        
        logger.info(f"Conversion terminée: {len(converted_files)}/{len(csv_files)} fichier(s) converti(s)")
        return converted_files
    
    def convert_specific_files(self, filenames: List[str]) -> List[Path]:
        """
        Convertit des fichiers CSV spécifiques
        
        Args:
            filenames: Liste des noms de fichiers CSV à convertir
            
        Returns:
            Liste des fichiers Parquet créés
        """
        converted_files = []
        
        for filename in filenames:
            csv_path = self.input_dir / filename
            if not csv_path.exists():
                logger.warning(f"Fichier non trouvé: {filename}")
                continue
            
            parquet_file = self.convert_file(csv_path)
            if parquet_file:
                converted_files.append(parquet_file)
        
        return converted_files


def main():
    """Point d'entrée principal"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Convertit des fichiers CSV en Parquet")
    parser.add_argument(
        "--input-dir",
        type=str,
        default=".",
        help="Répertoire contenant les fichiers CSV (défaut: répertoire courant)"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Répertoire de sortie pour les fichiers Parquet (défaut: input_dir/parquet)"
    )
    parser.add_argument(
        "--files",
        nargs="+",
        help="Fichiers CSV spécifiques à convertir (optionnel, sinon tous les CSV sont convertis)"
    )
    
    args = parser.parse_args()
    
    converter = CSVToParquetConverter(
        input_dir=args.input_dir,
        output_dir=args.output_dir
    )
    
    if args.files:
        converter.convert_specific_files(args.files)
    else:
        converter.convert_all()


if __name__ == "__main__":
    main()

