#include "../Source/PluginProcessor.h"
#include "../Source/PluginEditor.h"
int main(int argc, char** argv) {
    juce::ScopedJuceInitialiser_GUI init;
    KReductionProcessor p; p.prepareToPlay(48000, 512);
    p.grMeterDb = -12.0f;
    std::unique_ptr<juce::AudioProcessorEditor> ed(p.createEditor());
    ed->setVisible(true);
    auto* e = dynamic_cast<KReductionEditor*>(ed.get());
    e->setBounds(0,0,560,300); e->resized(); e->grShown = -12.0f;
    auto img = ed->createComponentSnapshot(ed->getLocalBounds(), true, 2.0f);
    juce::File out(argc > 1 ? argv[1] : "/tmp/kred.png"); out.deleteFile();
    juce::FileOutputStream os(out); juce::PNGImageFormat().writeImageToStream(img, os);
    (void) e; return 0;
}
