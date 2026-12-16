#pragma once
#include <juce_audio_processors/juce_audio_processors.h>
#include "KReductionDSP.h"
#include "Params.h"

class KReductionProcessor : public juce::AudioProcessor
{
public:
    KReductionProcessor();
    void prepareToPlay (double sampleRate, int samplesPerBlock) override;
    void releaseResources() override {}
    bool isBusesLayoutSupported (const BusesLayout&) const override;
    void processBlock (juce::AudioBuffer<float>&, juce::MidiBuffer&) override;
    void processBlock (juce::AudioBuffer<double>&, juce::MidiBuffer&) override;
    bool supportsDoublePrecisionProcessing() const override { return true; }

    juce::AudioProcessorEditor* createEditor() override;
    bool hasEditor() const override { return true; }
    const juce::String getName() const override { return "K-Reduction"; }
    bool acceptsMidi() const override { return false; }
    bool producesMidi() const override { return false; }
    double getTailLengthSeconds() const override { return 0.0; }
    int getNumPrograms() override { return 1; }
    int getCurrentProgram() override { return 0; }
    void setCurrentProgram (int) override {}
    const juce::String getProgramName (int) override { return "Default"; }
    void changeProgramName (int, const juce::String&) override {}
    void getStateInformation (juce::MemoryBlock&) override;
    void setStateInformation (const void*, int) override;

    juce::AudioProcessorValueTreeState apvts;
    std::atomic<float> meterGr { 0.0f };   // aktualna redukcja (dB, >= 0)

private:
    template <typename T> void process (juce::AudioBuffer<T>&);
    kred::Processor dsp;
    juce::LinearSmoothedValue<double> sGain, sMix, sInput, sSlay, sBody;
    std::atomic<float>* pGain; std::atomic<float>* pBody; std::atomic<float>* pSlay;
    std::atomic<float>* pMix;  std::atomic<float>* pInput; std::atomic<float>* pOn;
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR (KReductionProcessor)
};
