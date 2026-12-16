// KRedTester: in.wav out.wav [gain body slay mix]  -> render przez KReductionProcessor (ścieżka float, blok 512)
//             --snapshot out.png                      -> zrzut edytora
#include <juce_audio_formats/juce_audio_formats.h>
#include <juce_gui_basics/juce_gui_basics.h>
#include "PluginProcessor.h"

static void setP (KReductionProcessor& p, const juce::String& id, float v)
{
    auto* prm = p.apvts.getParameter (id);
    prm->setValueNotifyingHost (prm->convertTo0to1 (v));
}

int main (int argc, char** argv)
{
    juce::ScopedJuceInitialiser_GUI gui;
    if (argc >= 3 && juce::String (argv[1]) == "--snapshot")
    {
        KReductionProcessor p;
        p.prepareToPlay (48000.0, 512);
        std::unique_ptr<juce::AudioProcessorEditor> ed (p.createEditor());
        p.meterGr.store (7.5f);
        ed->setBounds (ed->getLocalBounds()); for (int i = 0; i < 40; ++i) dynamic_cast<juce::Timer*> (ed.get())->timerCallback();
        auto img = ed->createComponentSnapshot (ed->getLocalBounds(), true, 2.0f);
        juce::File f (juce::File::getCurrentWorkingDirectory().getChildFile (argv[2]));
        f.deleteFile();
        juce::FileOutputStream os (f);
        juce::PNGImageFormat().writeImageToStream (img, os);
        return 0;
    }
    if (argc < 3) { std::printf ("uzycie: KRedTester in.wav out.wav [gain body slay mix] | --snapshot out.png\n"); return 1; }
    const int block = juce::SystemStats::getEnvironmentVariable ("BLOCK", "512").getIntValue();
    juce::AudioFormatManager fm; fm.registerBasicFormats();
    auto cwd = juce::File::getCurrentWorkingDirectory();
    std::unique_ptr<juce::AudioFormatReader> rd (fm.createReaderFor (cwd.getChildFile (argv[1])));
    if (! rd) { std::printf ("nie moge czytac %s\n", argv[1]); return 1; }
    const int nc = (int) rd->numChannels, n = (int) rd->lengthInSamples;
    juce::AudioBuffer<float> buf (nc, n);
    rd->read (&buf, 0, n, 0, true, true);

    KReductionProcessor p;
    if (argc >= 7) { setP (p, kp::gain, std::atof (argv[3])); setP (p, kp::body, std::atof (argv[4]));
                     setP (p, kp::slay, std::atof (argv[5])); setP (p, kp::mix, std::atof (argv[6])); }
    p.setPlayConfigDetails (nc, nc, rd->sampleRate, block);
    p.prepareToPlay (rd->sampleRate, block);
    juce::MidiBuffer midi;
    for (int a = 0; a < n; a += block)
    {
        const int len = juce::jmin (block, n - a);
        juce::AudioBuffer<float> sub (buf.getArrayOfWritePointers(), nc, a, len);
        p.processBlock (sub, midi);
    }
    juce::File of (cwd.getChildFile (argv[2])); of.deleteFile();
    std::unique_ptr<juce::FileOutputStream> os (of.createOutputStream().release());
    std::unique_ptr<juce::AudioFormatWriter> wr (juce::WavAudioFormat().createWriterFor (os.get(), rd->sampleRate, (unsigned) nc, 32, {}, 0));
    if (! wr) { std::printf ("blad zapisu\n"); return 1; }
    os.release();
    wr->writeFromAudioSampleBuffer (buf, 0, n);
    return 0;
}
