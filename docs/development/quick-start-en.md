# Print Studio candidate quick start

Start the source application with `python main.py` after installing the dependencies listed in the project README. On Linux x86-64, extract the native archive and launch `./PrintStudio/PrintStudio`. The desktop uses the system Qt platform plugin and a local display. Set the interface language under Settings.

Open the Field Notes sample from Tools. Double-click an imported source to place it on the active sheet. Choose a layout tool, set the physical paper size and margins, and generate the pages. Use File → Save as for an editable project and File → Export for finished sheets. Choose Package project to include source assets.

Use Ctrl+T for a second project. Copy selected artwork and paste it in the destination tab. Choose Tools → Image filter stack for a selected bitmap. Reorder adjustments, compare source and result, and apply the stack. Use the element inspector to change coordinates, anchor or print visibility.

Tools → Workflow graph opens the node editor. Import `examples/graph.json`, select a layout node and choose Preview node. Running the complete graph writes a four-sheet PDF and its checksum manifest under the example's output directory. Choose fresh output paths when rerunning.

For command-line tool parameters run `python main.py tools`. Inspect a project with `python main.py check project.printstudio --json`. Exit status 2 indicates a preflight error and status 1 indicates a failed operation. Configure real print jobs in the OS driver and verify dimensions on your own device.
