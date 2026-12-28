from src.data.prices import export_prices

if __name__ == "__main__":
    try:
        count = export_prices()
    except (ValueError, OSError) as error:
        raise SystemExit(f"Échec de la collecte : {error}")
    print(f"prices.csv : {count} clôtures")
