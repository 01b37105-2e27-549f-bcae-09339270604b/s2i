from src.ImpactEditor import ImpactEditor


def main():
    """
    Main entry point for processing all height maps in the data folder.
    Builds histograms and annotated visualizations for each file.
    """

    impact_editor: ImpactEditor = ImpactEditor()
    impact_editor.run()

if __name__ == "__main__":
    main()
