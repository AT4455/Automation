if __name__ == "__main__":
    if "--once" in sys.argv:
        run_cycle()
    else:
        while True:
            run_cycle()
            print(f"Sleeping for {INTERVAL_HOURS} hour(s)...")
            time.sleep(INTERVAL_HOURS * 3600)