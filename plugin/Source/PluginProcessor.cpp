#include "PluginProcessor.h"
#include "PluginEditor.h"
#include "Params.h"

KReductionProcessor::KReductionProcessor()
    : AudioProcessor(BusesProperties().withInput("Input", juce::AudioChannelSet::stereo(), true)
                                      .withOutput("Output", juce::AudioChannelSet::stereo(), true)),
      apvts(*this, nullptr, "KRED", createLayout()) {}

bool KReductionProcessor::isBusesLayoutSupported(const BusesLayout& l) const {
    const auto out = l.getMainOutputChannelSet();
    if (out != juce::AudioChannelSet::mono() && out != juce::AudioChannelSet::stereo()) return false;
    return out == l.getMainInputChannelSet();
}

void KReductionProcessor::prepareToPlay(double sr, int) {
    dsp.prepare(sr);
    setLatencySamples(0);
}

template <typename T>
void KReductionProcessor::run(juce::AudioBuffer<T>& buf) {
    // Bez ScopedNoDenormals: denormale jak w modelu (null bit w bit); Apple Silicon liczy je bez kary.
    kred::Settings s;
    s.gainDb = apvts.getRawParameterValue(ParamID::gain)->load();
    s.bodyDb = apvts.getRawParameterValue(ParamID::body)->load();
    s.slay   = apvts.getRawParameterValue(ParamID::slay)->load();
    s.mix    = apvts.getRawParameterValue(ParamID::mix)->load();
    s.on     = apvts.getRawParameterValue(ParamID::on)->load() > 0.5f;
    dsp.set(s);
    double g = s.gainDb;
    dsp.process(buf.getArrayOfWritePointers(), buf.getNumChannels(), buf.getNumSamples(), &g);
    grMeterDb.store(s.on ? (float) (g - s.gainDb) : 0.0f);
}

void KReductionProcessor::processBlock(juce::AudioBuffer<float>& b, juce::MidiBuffer&) { run(b); }
void KReductionProcessor::processBlock(juce::AudioBuffer<double>& b, juce::MidiBuffer&) { run(b); }

void KReductionProcessor::getStateInformation(juce::MemoryBlock& d) {
    if (auto xml = apvts.copyState().createXml()) copyXmlToBinary(*xml, d);
}
void KReductionProcessor::setStateInformation(const void* data, int size) {
    if (auto xml = getXmlFromBinary(data, size))
        if (xml->hasTagName(apvts.state.getType())) apvts.replaceState(juce::ValueTree::fromXml(*xml));
}

juce::AudioProcessorEditor* KReductionProcessor::createEditor() { return new KReductionEditor(*this); }
#ifndef KRED_NO_FILTER
juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter() { return new KReductionProcessor(); }
#endif
