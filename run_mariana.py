import multiprocessing

from mariana import main  # Or: from mariana.app import main

if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
