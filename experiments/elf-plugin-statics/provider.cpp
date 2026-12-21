#include "cells.hpp"
// Private cells, one exported accessor.
API Word *provider_cell(unsigned key) { return local_cell(key); }
