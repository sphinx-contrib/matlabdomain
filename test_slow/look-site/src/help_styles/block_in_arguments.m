function y = block_in_arguments(x)
% BLOCK_IN_ARGUMENTS A block comment after an entry of an arguments block.
arguments
    x double
    %{
    A block comment after the entry of x.
    %}
end
y = x;
end
